@echo off
rem Budowa sidecara Tailscale (wymaga Go). Wynik: ..\ts-proxy.exe
cd /d %~dp0
go mod tidy
go build -o ..\ts-proxy.exe .
echo Gotowe: bin\ts-proxy.exe
