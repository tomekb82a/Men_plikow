// ts-proxy: sidecar Tailscale (tsnet) dla PLIKI.
// Działa w przestrzeni użytkownika: bez usługi, bez sterownika VPN, bez admina.
// Stan i klucze w katalogu --state (PLIKI-dane\ts), SOCKS5 tylko na 127.0.0.1.
package main

import (
	"context"
	"flag"
	"fmt"
	"log"
	"net"
	"os"
	"path/filepath"

	"tailscale.com/net/socks5"
	"tailscale.com/tsnet"
)

func main() {
	state := flag.String("state", "", "katalog stanu tsnet (PLIKI-dane\\ts)")
	hostname := flag.String("hostname", "pliki", "nazwa urządzenia w tailnecie")
	socksAddr := flag.String("socks5", "127.0.0.1:1055", "adres SOCKS5 (tylko localhost)")
	flag.Parse()
	if *state == "" {
		log.Fatal("brak --state")
	}
	if err := os.MkdirAll(*state, 0o700); err != nil {
		log.Fatal(err)
	}
	srv := &tsnet.Server{
		Hostname: *hostname,
		Dir:      *state,
		UserLogf: func(format string, args ...any) {
			msg := fmt.Sprintf(format, args...)
			log.Print(msg)
			// Link logowania zapisujemy dla UI PLIKI.
			for _, prefix := range []string{"https://login.tailscale.com/"} {
				if i := indexOf(msg, prefix); i >= 0 {
					url := msg[i:]
					if j := indexOf(url, " "); j >= 0 {
						url = url[:j]
					}
					_ = os.WriteFile(filepath.Join(*state, "auth-url.txt"),
						[]byte(url), 0o600)
				}
			}
		},
	}
	defer srv.Close()
	if _, err := srv.Up(context.Background()); err != nil {
		log.Fatalf("tsnet Up: %v", err)
	}
	_ = os.Remove(filepath.Join(*state, "auth-url.txt"))
	ln, err := net.Listen("tcp", *socksAddr)
	if err != nil {
		log.Fatal(err)
	}
	log.Printf("ts-proxy: SOCKS5 na %s, urządzenie %s", *socksAddr, *hostname)
	proxy := &socks5.Server{
		Dialer: func(ctx context.Context, network, addr string) (net.Conn, error) {
			return srv.Dial(ctx, network, addr)
		},
	}
	log.Fatal(proxy.Serve(ln))
}

func indexOf(s, sub string) int {
	for i := 0; i+len(sub) <= len(s); i++ {
		if s[i:i+len(sub)] == sub {
			return i
		}
	}
	return -1
}
