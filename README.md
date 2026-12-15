# InfoDesk Custom Multi-Platform Client (AGPL-3.0)

Custom build automation for the **InfoDesk** remote support client (Windows x64, Ubuntu amd64 `.deb`, and Android `arm64-v8a` `.apk`) based on upstream [RustDesk 1.4.6](https://github.com/rustdesk/rustdesk/releases/tag/1.4.6), distributed under **AGPL-3.0**.

## Workflows Oficiais (GitHub Actions)
- **Windows x64 (`.github/workflows/build-infodesk.yml`):** gera `InfoDesk_Installer.exe` (`infodesk-windows-x64`).
- **Ubuntu amd64 (`.github/workflows/build-infodesk-linux.yml`):** gera `infodesk-ubuntu-amd64.deb` (`infodesk-ubuntu-amd64`), com pacote `infodesk`, serviço `infodesk.service` e dependências `t64` (Ubuntu 22.04/24.04/26.04).
- **Android arm64 (`.github/workflows/build-infodesk-android.yml`):** gera `infoDesk-android-arm64.apk` (`infodesk-android-arm64`).

## Customizations Applied at Build Time
- `APP_NAME = "InfoDesk"` (Windows service `InfoDesk`, Linux service `infodesk`, `InfoDesk.toml` / `InfoDesk2.toml`, Android label `InfoDesk`)
- Built-in rendezvous server IP (`191.252.184.224`) and Ed25519 public key
- Native InfoSistemas branding icons (`assets/app_icon.ico`, PNG icons, Android mipmaps) and metadata
- Deep-link compatibility for both `infodesk://` and `rustdesk://`
- Silent mode compliance when `allow-hide-cm = 'Y'` is configured in `InfoDesk2.toml` (no tray icon or Connection Manager popup)
- Disabled desktop shortcut, toast popup on `--silent-install` and unauthorized service stop/uninstall
