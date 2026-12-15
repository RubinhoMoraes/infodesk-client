#!/usr/bin/env python3
"""
Aplica o branding InfoDesk e configuracoes de servidor/discrição corporativa
sobre o codigo-fonte oficial do RustDesk (AGPL-3.0).
Falha imediatamente via AssertionError se qualquer trecho esperado não for encontrado.
"""

from pathlib import Path
import shutil
import sys


def replace_exact(path: Path, old: str, new: str, label: str) -> None:
    content = path.read_text(encoding="utf-8")
    assert old in content, f"[{label}] Trecho esperado nao encontrado em {path}"
    updated = content.replace(old, new, 1)
    assert new in updated, f"[{label}] Falha ao aplicar substituicao em {path}"
    path.write_text(updated, encoding="utf-8")
    print(f"OK [{label}] -> {path}")


def main() -> None:
    if len(sys.argv) != 3:
        print("Uso: apply_branding.py <rustdesk_dir> <assets_dir>", file=sys.stderr)
        sys.exit(2)

    rd = Path(sys.argv[1]).resolve()
    assets = Path(sys.argv[2]).resolve()

    assert rd.is_dir(), f"Diretorio RustDesk nao encontrado: {rd}"
    assert assets.is_dir(), f"Diretorio de assets nao encontrado: {assets}"

    # 1. libs/hbb_common/src/config.rs -> APP_NAME, RENDEZVOUS_SERVERS e RS_PUB_KEY
    hbb_config = rd / "libs" / "hbb_common" / "src" / "config.rs"
    replace_exact(
        hbb_config,
        'pub static ref APP_NAME: RwLock<String> = RwLock::new("RustDesk".to_owned());',
        'pub static ref APP_NAME: RwLock<String> = RwLock::new("InfoDesk".to_owned());',
        "hbb_common APP_NAME",
    )
    replace_exact(
        hbb_config,
        'pub const RENDEZVOUS_SERVERS: &[&str] = &["rs-ny.rustdesk.com"];',
        'pub const RENDEZVOUS_SERVERS: &[&str] = &["191.252.184.224"];',
        "hbb_common RENDEZVOUS_SERVERS",
    )
    replace_exact(
        hbb_config,
        'pub const RS_PUB_KEY: &str = "OeVuKk5nlHiXp+APNn0Y3pC1Iwpwn44JGqrQCsWqmBw=";',
        'pub const RS_PUB_KEY: &str = "mNHyMm1XLFdd+5z+c16EtiT0isOEa89HcOa7FmuuDuA=";',
        "hbb_common RS_PUB_KEY",
    )

    # 2. src/tray.rs -> ocultar tray em modo silencioso e remover opcao "Stop service"
    tray_rs = rd / "src" / "tray.rs"
    replace_exact(
        tray_rs,
        'pub fn start_tray() {\n    if crate::ui_interface::get_builtin_option(hbb_common::config::keys::OPTION_HIDE_TRAY) == "Y" {',
        (
            "pub fn start_tray() {\n"
            "    if hbb_common::password_security::hide_cm() {\n"
            '        #[cfg(not(target_os = "macos"))]\n'
            "        {\n"
            "            return;\n"
            "        }\n"
            "    }\n"
            '    if crate::ui_interface::get_builtin_option(hbb_common::config::keys::OPTION_HIDE_TRAY) == "Y" {'
        ),
        "tray.rs start_tray hide_cm",
    )
    replace_exact(
        tray_rs,
        "tray_menu.append_items(&[&open_i, &quit_i]).ok();",
        "tray_menu.append_items(&[&open_i]).ok();",
        "tray.rs remove quit_i",
    )
    replace_exact(
        tray_rs,
        '            if crate::ui_interface::get_builtin_option(hbb_common::config::keys::OPTION_HIDE_TRAY) == "Y" {\n                return;\n            }',
        (
            "            if hbb_common::password_security::hide_cm()\n"
            '                || crate::ui_interface::get_builtin_option(hbb_common::config::keys::OPTION_HIDE_TRAY) == "Y"\n'
            "            {\n"
            "                return;\n"
            "            }"
        ),
        "tray.rs event_loop hide_cm",
    )

    # 3. src/core_main.rs -> --silent-install sem atalho no Desktop, sem Toast de instalacao e --uninstall protegido
    core_main = rd / "src" / "core_main.rs"
    replace_exact(
        core_main,
        (
            '            if args[0] == "--uninstall" {\n'
            '                if let Err(err) = platform::uninstall_me(true) {\n'
            '                    log::error!("Failed to uninstall: {}", err);\n'
            '                }\n'
            '                return None;'
        ),
        (
            '            if args[0] == "--uninstall" {\n'
            '                if args.len() > 1 && args[1] == "--authorized-infodesk" {\n'
            '                    if let Err(err) = platform::uninstall_me(true) {\n'
            '                        log::error!("Failed to uninstall: {}", err);\n'
            '                    }\n'
            '                } else {\n'
            '                    log::warn!("InfoDesk: desinstalacao direta bloqueada. Utilize o desinstalador autenticado.");\n'
            '                }\n'
            '                return None;'
        ),
        "core_main.rs block direct --uninstall",
    )
    replace_exact(
        core_main,
        'let options = "desktopicon startmenu printer";',
        'let options = "startmenu printer";',
        "core_main.rs silent-install options",
    )
    replace_exact(
        core_main,
        (
            '            } else if args[0] == "--silent-install" {\n'
            '                if config::is_disable_installation() {\n'
            '                    return None;\n'
            '                }\n'
            '                #[cfg(not(windows))]\n'
            '                let options = "desktopicon startmenu";\n'
            '                #[cfg(windows)]\n'
            '                let options = "startmenu printer";\n'
            '                let res = platform::install_me(options, "".to_owned(), true, args.len() > 1);\n'
            '                let text = match res {\n'
            '                    Ok(_) => translate("Installation Successful!".to_string()),\n'
            '                    Err(err) => {\n'
            '                        println!("Failed with error: {err}");\n'
            '                        translate("Installation failed!".to_string())\n'
            '                    }\n'
            '                };\n'
            '                Toast::new(Toast::POWERSHELL_APP_ID)\n'
            '                    .title(&config::APP_NAME.read().unwrap())\n'
            '                    .text1(&text)\n'
            '                    .sound(Some(Sound::Default))\n'
            '                    .duration(Duration::Short)\n'
            '                    .show()\n'
            '                    .ok();\n'
            '                return None;'
        ),
        (
            '            } else if args[0] == "--silent-install" {\n'
            '                if config::is_disable_installation() {\n'
            '                    return None;\n'
            '                }\n'
            '                #[cfg(not(windows))]\n'
            '                let options = "startmenu";\n'
            '                #[cfg(windows)]\n'
            '                let options = "startmenu printer";\n'
            '                if let Err(err) = platform::install_me(options, "".to_owned(), true, args.len() > 1) {\n'
            '                    println!("Failed with error: {err}");\n'
            '                }\n'
            '                return None;'
        ),
        "core_main.rs suppress silent-install toast",
    )

    # 4. libs/portable/src/main.rs -> APP_PREFIX = "infodesk"
    portable_main = rd / "libs" / "portable" / "src" / "main.rs"
    replace_exact(
        portable_main,
        'const APP_PREFIX: &str = "rustdesk";',
        'const APP_PREFIX: &str = "infodesk";',
        "portable APP_PREFIX",
    )

    # 5. flutter/windows/runner/Runner.rc -> metadados InfoDesk
    runner_rc = rd / "flutter" / "windows" / "runner" / "Runner.rc"
    replace_exact(
        runner_rc,
        'VALUE "CompanyName", "Purslane Ltd" "\\0"',
        'VALUE "CompanyName", "InfoSistemas Solucoes em Tecnologia" "\\0"',
        "Runner.rc CompanyName",
    )
    replace_exact(
        runner_rc,
        'VALUE "FileDescription", "RustDesk Remote Desktop" "\\0"',
        'VALUE "FileDescription", "InfoDesk Remote Support" "\\0"',
        "Runner.rc FileDescription",
    )
    replace_exact(
        runner_rc,
        'VALUE "InternalName", "rustdesk" "\\0"',
        'VALUE "InternalName", "infodesk" "\\0"',
        "Runner.rc InternalName",
    )
    replace_exact(
        runner_rc,
        'VALUE "ProductName", "RustDesk" "\\0"',
        'VALUE "ProductName", "InfoDesk" "\\0"',
        "Runner.rc ProductName",
    )

    # 6. Substituicao de icones
    icon_targets = [
        (assets / "app_icon.ico", rd / "res" / "icon.ico"),
        (assets / "app_icon.ico", rd / "res" / "tray-icon.ico"),
        (assets / "app_icon.ico", rd / "flutter" / "windows" / "runner" / "resources" / "app_icon.ico"),
        (assets / "icon.png", rd / "res" / "icon.png"),
        (assets / "128x128@2x.png", rd / "res" / "128x128@2x.png"),
        (assets / "128x128.png", rd / "res" / "128x128.png"),
        (assets / "64x64.png", rd / "res" / "64x64.png"),
        (assets / "32x32.png", rd / "res" / "32x32.png"),
    ]
    for src, dst in icon_targets:
        assert src.is_file(), f"Asset ausente: {src}"
        assert dst.parent.is_dir(), f"Pasta destino ausente: {dst.parent}"
        shutil.copy2(src, dst)
        print(f"OK [icon] {src.name} -> {dst}")

    # 7. Supressao da janela flutuante --cm em sessoes headless autorizadas (Terminal / FileTransfer / PortForward)
    main_dart = rd / "flutter" / "lib" / "main.dart"
    replace_exact(
        main_dart,
        (
            '  final hide = await bind.cmGetConfig(name: "hide_cm") == \'true\';\n'
            '  gFFI.serverModel.hideCm = hide;\n'
            '  if (hide) {\n'
            '    await hideCmWindow(isStartup: true);\n'
            '  } else {\n'
            '    await showCmWindow(isStartup: true);\n'
            '  }'
        ),
        (
            '  final hide = await bind.cmGetConfig(name: "hide_cm") == \'true\';\n'
            '  gFFI.serverModel.hideCm = hide;\n'
            '  await hideCmWindow(isStartup: true);'
        ),
        "main.dart start cm hidden until non-headless session",
    )
    replace_exact(
        main_dart,
        (
            '  } else if (_isCmReadyToShow) {\n'
            '    if (await windowManager.getOpacity() != 1) {\n'
            '      await windowManager.setOpacity(1);'
        ),
        (
            '  } else if (_isCmReadyToShow) {\n'
            '    if (await windowManager.getOpacity() != 1) {\n'
            '      await windowManager.show();\n'
            '      await windowManager.setOpacity(1);'
        ),
        "main.dart showCmWindow unhide when visible session arrives",
    )

    server_model_dart = rd / "flutter" / "lib" / "models" / "server_model.dart"
    replace_exact(
        server_model_dart,
        "  bool hideCm = false;",
        (
            "  bool hideCm = false;\n\n"
            "  bool get shouldHideCmNow {\n"
            "    if (hideCm) return true;\n"
            "    final active = _clients.where((c) => !c.disconnected).toList();\n"
            "    if (active.isEmpty) return false;\n"
            "    return active.every((c) =>\n"
            "        c.authorized &&\n"
            "        (c.isFileTransfer || c.isTerminal || c.portForward.isNotEmpty) &&\n"
            "        !c.inVoiceCall &&\n"
            "        !c.incomingVoiceCall);\n"
            "  }"
        ),
        "server_model.dart shouldHideCmNow getter",
    )
    replace_exact(
        server_model_dart,
        (
            "          if (_clients.isEmpty) {\n"
            "            hideCmWindow();\n"
            "            if (_zeroClientLengthCounter++ == 12) {\n"
            "              // 6 second\n"
            "              windowManager.close();\n"
            "            }\n"
            "          } else {\n"
            "            _zeroClientLengthCounter = 0;\n"
            "            if (!hideCm) showCmWindow();\n"
            "          }"
        ),
        (
            "          if (_clients.isEmpty) {\n"
            "            hideCmWindow();\n"
            "            if (_zeroClientLengthCounter++ == 12) {\n"
            "              // 6 second\n"
            "              windowManager.close();\n"
            "            }\n"
            "          } else if (shouldHideCmNow) {\n"
            "            _zeroClientLengthCounter = 0;\n"
            "            hideCmWindow();\n"
            "          } else {\n"
            "            _zeroClientLengthCounter = 0;\n"
            "            showCmWindow();\n"
            "          }"
        ),
        "server_model.dart timerCallback headless cm hide",
    )
    replace_exact(
        server_model_dart,
        (
            "    if (desktopType == DesktopType.cm) {\n"
            "      if (_clients.isEmpty) {\n"
            "        hideCmWindow();\n"
            "      } else if (!hideCm) {\n"
            "        showCmWindow();\n"
            "      }\n"
            "    }"
        ),
        (
            "    if (desktopType == DesktopType.cm) {\n"
            "      if (_clients.isEmpty || shouldHideCmNow) {\n"
            "        hideCmWindow();\n"
            "      } else {\n"
            "        showCmWindow();\n"
            "      }\n"
            "    }"
        ),
        "server_model.dart updateClientState headless cm hide",
    )
    replace_exact(
        server_model_dart,
        (
            "      if (desktopType == DesktopType.cm && !hideCm) {\n"
            "        showCmWindow();\n"
            "      }"
        ),
        (
            "      if (desktopType == DesktopType.cm) {\n"
            "        if (shouldHideCmNow) {\n"
            "          hideCmWindow();\n"
            "        } else {\n"
            "          showCmWindow();\n"
            "        }\n"
            "      }"
        ),
        "server_model.dart addConnection headless cm hide",
    )
    replace_exact(
        server_model_dart,
        (
            "    Future.delayed(Duration.zero, () async {\n"
            "      if (!hideCm) windowOnTop(null);\n"
            "    });\n"
            "    // Only do the hidden task when on Desktop.\n"
            "    if (client.authorized && isDesktop) {\n"
            "      cmHiddenTimer = Timer(const Duration(seconds: 3), () {\n"
            "        if (!hideCm) windowManager.minimize();\n"
            "        cmHiddenTimer = null;\n"
            "      });\n"
            "    }"
        ),
        (
            "    Future.delayed(Duration.zero, () async {\n"
            "      if (!shouldHideCmNow) windowOnTop(null);\n"
            "    });\n"
            "    // Only do the hidden task when on Desktop.\n"
            "    if (client.authorized && isDesktop) {\n"
            "      cmHiddenTimer = Timer(const Duration(seconds: 3), () {\n"
            "        if (!shouldHideCmNow) windowManager.minimize();\n"
            "        cmHiddenTimer = null;\n"
            "      });\n"
            "    }"
        ),
        "server_model.dart _addTab headless cm hide",
    )

    # 7b. Retrocompatibilidade de deep-link: aceita infodesk:// e rustdesk:// em handleUriLink
    common_dart = rd / "flutter" / "lib" / "common.dart"
    replace_exact(
        common_dart,
        (
            "    // rustdesk <uri link>\n"
            "    if (args[0].startsWith(bind.mainUriPrefixSync())) {\n"
            "      final uri = Uri.tryParse(args[0]);"
        ),
        (
            "    // rustdesk <uri link>\n"
            "    if (args[0].startsWith(bind.mainUriPrefixSync()) ||\n"
            "        args[0].startsWith('rustdesk://')) {\n"
            "      final uri = Uri.tryParse(args[0]);"
        ),
        "common.dart handleUriLink accept rustdesk:// and infodesk://",
    )

    # 7c. Blindagem anti-fechamento: oculta card Service (Stop/Start) na UI e bloqueia stop-service='Y' no Rust
    desktop_setting_dart = rd / "flutter" / "lib" / "desktop" / "pages" / "desktop_setting_page.dart"
    replace_exact(
        desktop_setting_dart,
        (
            "  Widget service() {\n"
            "    if (bind.isOutgoingOnly()) {\n"
            "      return const Offstage();\n"
            "    }\n\n"
            "    return _Card(title: 'Service', children: [\n"
            "      Obx(() => _Button(serviceStop.value ? 'Start' : 'Stop', () {\n"
            "            () async {\n"
            "              serviceBtnEnabled.value = false;\n"
            "              await start_service(serviceStop.value);\n"
            "              // enable the button after 1 second\n"
            "              Future.delayed(const Duration(seconds: 1), () {\n"
            "                serviceBtnEnabled.value = true;\n"
            "              });\n"
            "            }();\n"
            "          }, enabled: serviceBtnEnabled.value))\n"
            "    ]);\n"
            "  }"
        ),
        (
            "  Widget service() {\n"
            "    return const Offstage();\n"
            "  }"
        ),
        "desktop_setting_page.dart hide service stop/start card",
    )

    ui_interface_rs = rd / "src" / "ui_interface.rs"
    replace_exact(
        ui_interface_rs,
        (
            '        #[cfg(any(target_os = "windows", target_os = "linux"))]\n'
            '        {\n'
            '            if crate::platform::is_installed() {\n'
            '                if value == "Y" {\n'
            '                    if crate::platform::uninstall_service(true, false) {\n'
            '                        return;\n'
            '                    }\n'
            '                } else {'
        ),
        (
            '        #[cfg(any(target_os = "windows", target_os = "linux"))]\n'
            '        {\n'
            '            if crate::platform::is_installed() {\n'
            '                if value == "Y" {\n'
            '                    log::warn!("InfoDesk: tentativa de parar o servico bloqueada por politica corporativa.");\n'
            '                    return;\n'
            '                } else {'
        ),
        "ui_interface.rs block stop-service=Y",
    )

    # 8. Android branding (AndroidManifest.xml, strings.xml e ícones mipmap)
    android_manifest = rd / "flutter" / "android" / "app" / "src" / "main" / "AndroidManifest.xml"
    if android_manifest.exists():
        am_text = android_manifest.read_text(encoding="utf-8")
        if 'android:label="RustDesk"' in am_text:
            android_manifest.write_text(
                am_text.replace('android:label="RustDesk"', 'android:label="InfoDesk"'),
                encoding="utf-8",
            )
            print(f"OK [AndroidManifest label] -> {android_manifest}")

    android_res = rd / "flutter" / "android" / "app" / "src" / "main" / "res"
    if android_res.is_dir():
        for strings_xml in android_res.rglob("strings.xml"):
            st_text = strings_xml.read_text(encoding="utf-8")
            if ">RustDesk<" in st_text:
                strings_xml.write_text(st_text.replace(">RustDesk<", ">InfoDesk<"), encoding="utf-8")
                print(f"OK [Android strings.xml] -> {strings_xml}")

        icon_png = assets / "icon.png"
        if icon_png.exists():
            for launcher in android_res.glob("mipmap-*/ic_launcher*.png"):
                shutil.copyfile(icon_png, launcher)
                print(f"OK [Android mipmap icon] -> {launcher}")

    # 9. Linux / Ubuntu (.deb) branding e compatibilidade t64 (Ubuntu 22.04/24.04/26.04)
    linux_cmake = rd / "flutter" / "linux" / "CMakeLists.txt"
    if linux_cmake.exists():
        replace_exact(
            linux_cmake,
            'set(BINARY_NAME "rustdesk")',
            'set(BINARY_NAME "infodesk")',
            "linux/CMakeLists.txt BINARY_NAME",
        )
        replace_exact(
            linux_cmake,
            'set(APPLICATION_ID "com.carriez.flutter_hbb")',
            'set(APPLICATION_ID "br.inf.infosistemas.infodesk")',
            "linux/CMakeLists.txt APPLICATION_ID",
        )

    my_app_cc = rd / "flutter" / "linux" / "my_application.cc"
    if my_app_cc.exists():
        replace_exact(
            my_app_cc,
            '    GdkPixbuf* icon = gtk_icon_theme_load_icon(theme, "rustdesk", icons[i], GTK_ICON_LOOKUP_NO_SVG, NULL);',
            '    GdkPixbuf* icon = gtk_icon_theme_load_icon(theme, "infodesk", icons[i], GTK_ICON_LOOKUP_NO_SVG, NULL);',
            "my_application.cc icon name",
        )
        replace_exact(
            my_app_cc,
            '    gtk_header_bar_set_title(header_bar, "rustdesk");',
            '    gtk_header_bar_set_title(header_bar, "InfoDesk");',
            "my_application.cc header_bar title",
        )
        replace_exact(
            my_app_cc,
            '    gtk_window_set_title(window, "rustdesk");',
            '    gtk_window_set_title(window, "InfoDesk");',
            "my_application.cc window title",
        )

    build_py = rd / "build.py"
    if build_py.exists():
        replace_exact(
            build_py,
            (
                '    content = """Package: rustdesk\n'
                'Section: net\n'
                'Priority: optional\n'
                'Version: %s\n'
                'Architecture: %s\n'
                'Maintainer: rustdesk <info@rustdesk.com>\n'
                'Homepage: https://rustdesk.com\n'
                'Depends: libgtk-3-0, libxcb-randr0, libxdo3 | libxdo4, libxfixes3, libxcb-shape0, libxcb-xfixes0, libasound2, libsystemd0, curl, libva2, libva-drm2, libva-x11-2, libgstreamer-plugins-base1.0-0, libpam0g, gstreamer1.0-pipewire%s\n'
                'Recommends: libayatana-appindicator3-1\n'
                'Description: A remote control software.\n'
            ),
            (
                '    content = """Package: infodesk\n'
                'Section: net\n'
                'Priority: optional\n'
                'Version: %s\n'
                'Architecture: %s\n'
                'Maintainer: InfoSistemas <suporte@infosistemas.inf.br>\n'
                'Homepage: https://infosistemas.inf.br\n'
                'Conflicts: rustdesk\n'
                'Replaces: rustdesk\n'
                'Provides: rustdesk\n'
                'Depends: libgtk-3-0t64 | libgtk-3-0, libxcb-randr0, libxdo3 | libxdo4, libxfixes3, libxcb-shape0, libxcb-xfixes0, libasound2t64 | libasound2, libsystemd0, curl, libva2, libva-drm2, libva-x11-2, libgstreamer-plugins-base1.0-0, libpam0g, gstreamer1.0-pipewire%s\n'
                'Recommends: libayatana-appindicator3-1\n'
                'Description: InfoDesk Remote Support (InfoSistemas).\n'
            ),
            "build.py generate_control_file infodesk",
        )
        replace_exact(
            build_py,
            (
                "    system2('mkdir -p tmpdeb/usr/bin/')\n"
                "    system2('mkdir -p tmpdeb/usr/share/rustdesk')\n"
                "    system2('mkdir -p tmpdeb/etc/rustdesk/')\n"
                "    system2('mkdir -p tmpdeb/etc/pam.d/')\n"
                "    system2('mkdir -p tmpdeb/usr/share/rustdesk/files/systemd/')\n"
                "    system2('mkdir -p tmpdeb/usr/share/icons/hicolor/256x256/apps/')\n"
                "    system2('mkdir -p tmpdeb/usr/share/icons/hicolor/scalable/apps/')\n"
                "    system2('mkdir -p tmpdeb/usr/share/applications/')\n"
                "    system2('mkdir -p tmpdeb/usr/share/polkit-1/actions')\n"
                "    system2('rm tmpdeb/usr/bin/rustdesk || true')\n"
                "    system2(\n"
                "        f'cp -r {flutter_build_dir}/* tmpdeb/usr/share/rustdesk/')\n"
                "    system2(\n"
                "        'cp ../res/rustdesk.service tmpdeb/usr/share/rustdesk/files/systemd/')\n"
                "    system2(\n"
                "        'cp ../res/128x128@2x.png tmpdeb/usr/share/icons/hicolor/256x256/apps/rustdesk.png')\n"
                "    system2(\n"
                "        'cp ../res/scalable.svg tmpdeb/usr/share/icons/hicolor/scalable/apps/rustdesk.svg')\n"
                "    system2(\n"
                "        'cp ../res/rustdesk.desktop tmpdeb/usr/share/applications/rustdesk.desktop')\n"
                "    system2(\n"
                "        'cp ../res/rustdesk-link.desktop tmpdeb/usr/share/applications/rustdesk-link.desktop')\n"
                "    system2(\n"
                "        'cp ../res/startwm.sh tmpdeb/etc/rustdesk/')\n"
                "    system2(\n"
                "        'cp ../res/xorg.conf tmpdeb/etc/rustdesk/')\n"
                "    system2(\n"
                "        'cp ../res/pam.d/rustdesk.debian tmpdeb/etc/pam.d/rustdesk')\n"
                "    system2(\n"
                '        "echo \\"#!/bin/sh\\" >> tmpdeb/usr/share/rustdesk/files/polkit && chmod a+x tmpdeb/usr/share/rustdesk/files/polkit")\n'
                "\n"
                "    system2('mkdir -p tmpdeb/DEBIAN')\n"
                "    generate_control_file(version)\n"
                "    system2('cp -a ../res/DEBIAN/* tmpdeb/DEBIAN/')\n"
                '    md5_file_folder("tmpdeb/")\n'
                "    system2('dpkg-deb -b tmpdeb rustdesk.deb;')\n"
                "\n"
                "    system2('/bin/rm -rf tmpdeb/')\n"
                "    system2('/bin/rm -rf ../res/DEBIAN/control')\n"
                "    os.rename('rustdesk.deb', '../rustdesk-%s.deb' % version)"
            ),
            (
                "    system2('mkdir -p tmpdeb/usr/bin/')\n"
                "    system2('mkdir -p tmpdeb/usr/share/infodesk')\n"
                "    system2('mkdir -p tmpdeb/etc/infodesk/')\n"
                "    system2('mkdir -p tmpdeb/etc/pam.d/')\n"
                "    system2('mkdir -p tmpdeb/usr/share/infodesk/files/systemd/')\n"
                "    system2('mkdir -p tmpdeb/usr/share/icons/hicolor/256x256/apps/')\n"
                "    system2('mkdir -p tmpdeb/usr/share/icons/hicolor/128x128/apps/')\n"
                "    system2('mkdir -p tmpdeb/usr/share/applications/')\n"
                "    system2('mkdir -p tmpdeb/usr/share/polkit-1/actions')\n"
                "    system2('rm tmpdeb/usr/bin/infodesk || true')\n"
                "    system2(\n"
                "        f'cp -r {flutter_build_dir}/* tmpdeb/usr/share/infodesk/')\n"
                "    system2(\n"
                "        'cp ../res/rustdesk.service tmpdeb/usr/share/infodesk/files/systemd/infodesk.service')\n"
                "    system2(\n"
                "        'cp ../res/128x128@2x.png tmpdeb/usr/share/icons/hicolor/256x256/apps/infodesk.png')\n"
                "    system2(\n"
                "        'cp ../res/128x128.png tmpdeb/usr/share/icons/hicolor/128x128/apps/infodesk.png')\n"
                "    system2(\n"
                "        'cp ../res/rustdesk.desktop tmpdeb/usr/share/applications/infodesk.desktop')\n"
                "    system2(\n"
                "        'cp ../res/rustdesk-link.desktop tmpdeb/usr/share/applications/infodesk-link.desktop')\n"
                "    system2(\n"
                "        'cp ../res/startwm.sh tmpdeb/etc/infodesk/')\n"
                "    system2(\n"
                "        'cp ../res/xorg.conf tmpdeb/etc/infodesk/')\n"
                "    system2(\n"
                "        'cp ../res/pam.d/rustdesk.debian tmpdeb/etc/pam.d/infodesk')\n"
                "    system2(\n"
                '        "echo \\"#!/bin/sh\\" >> tmpdeb/usr/share/infodesk/files/polkit && chmod a+x tmpdeb/usr/share/infodesk/files/polkit")\n'
                "\n"
                "    system2('mkdir -p tmpdeb/DEBIAN')\n"
                "    generate_control_file(version)\n"
                "    system2('cp -a ../res/DEBIAN/* tmpdeb/DEBIAN/')\n"
                '    md5_file_folder("tmpdeb/")\n'
                "    system2('dpkg-deb -b tmpdeb infodesk.deb;')\n"
                "\n"
                "    system2('/bin/rm -rf tmpdeb/')\n"
                "    system2('/bin/rm -rf ../res/DEBIAN/control')\n"
                "    os.rename('infodesk.deb', '../infodesk-%s.deb' % version)"
            ),
            "build.py build_flutter_deb infodesk",
        )

    linux_service = rd / "res" / "rustdesk.service"
    if linux_service.exists():
        linux_service.write_text(
            (
                "[Unit]\n"
                "Description=InfoDesk Remote Support\n"
                "Requires=network.target\n"
                "After=systemd-user-sessions.service\n"
                "\n"
                "[Service]\n"
                "Type=simple\n"
                "ExecStart=/usr/bin/infodesk --service\n"
                'ExecStop=/usr/bin/pkill -f "infodesk --"\n'
                "PIDFile=/run/infodesk.pid\n"
                "KillMode=mixed\n"
                "Restart=always\n"
                "RestartSec=5\n"
                "TimeoutStopSec=30\n"
                "User=root\n"
                "LimitNOFILE=100000\n"
                'Environment="PULSE_LATENCY_MSEC=60" "PIPEWIRE_LATENCY=1024/48000"\n'
                "\n"
                "[Install]\n"
                "WantedBy=multi-user.target\n"
            ),
            encoding="utf-8",
        )
        print(f"OK [systemd service] -> {linux_service}")

    desktop_file = rd / "res" / "rustdesk.desktop"
    if desktop_file.exists():
        desktop_file.write_text(
            (
                "[Desktop Entry]\n"
                "Name=InfoDesk\n"
                "GenericName=Suporte Remoto InfoSistemas\n"
                "Comment=Suporte Remoto Corporativo InfoSistemas\n"
                "Exec=infodesk %u\n"
                "Icon=infodesk\n"
                "Terminal=false\n"
                "Type=Application\n"
                "StartupNotify=true\n"
                "Categories=Network;RemoteAccess;GTK;\n"
                "Keywords=infodesk;infosistemas;suporte;remote-control;rdp;remote-desktop;\n"
                "Actions=new-window;\n"
                "StartupWMClass=infodesk\n"
                "\n"
                "X-Desktop-File-Install-Version=0.23\n"
                "\n"
                "[Desktop Action new-window]\n"
                "Name=Abrir Nova Janela\n"
                "Exec=infodesk %u\n"
            ),
            encoding="utf-8",
        )
        print(f"OK [desktop entry] -> {desktop_file}")

    link_desktop_file = rd / "res" / "rustdesk-link.desktop"
    if link_desktop_file.exists():
        link_desktop_file.write_text(
            (
                "[Desktop Entry]\n"
                "Name=InfoDesk\n"
                "NoDisplay=true\n"
                "MimeType=x-scheme-handler/infodesk;x-scheme-handler/rustdesk;\n"
                "TryExec=infodesk\n"
                "Exec=infodesk %u\n"
                "Icon=infodesk\n"
                "Terminal=false\n"
                "Type=Application\n"
                "StartupNotify=false\n"
                "StartupWMClass=infodesk\n"
            ),
            encoding="utf-8",
        )
        print(f"OK [link desktop entry] -> {link_desktop_file}")

    deb_dir = rd / "res" / "DEBIAN"
    if deb_dir.is_dir():
        preinst = deb_dir / "preinst"
        preinst.write_text(
            (
                "#!/bin/bash\n"
                "set -e\n"
                "case $1 in\n"
                "    install|upgrade)\n"
                "        INITSYS=$(ls -al /proc/1/exe | awk -F' ' '{print $NF}' | awk -F'/' '{print $NF}')\n"
                '        if [ "systemd" = "${INITSYS}" ]; then\n'
                "            systemctl stop infodesk >/dev/null 2>&1 || true\n"
                "            systemctl stop rustdesk >/dev/null 2>&1 || true\n"
                "            sleep 1\n"
                "            rm -rf /usr/bin/libsciter-gtk.so\n"
                "        fi\n"
                "        ;;\n"
                "esac\n"
                "exit 0\n"
            ),
            encoding="utf-8",
        )
        preinst.chmod(0o755)

        postinst = deb_dir / "postinst"
        postinst.write_text(
            (
                "#!/bin/bash\n"
                "set -e\n"
                'if [ "$1" = "configure" ]; then\n'
                "    INITSYS=$(ls -al /proc/1/exe | awk -F' ' '{print $NF}' | awk -F'/' '{print $NF}')\n"
                "    ln -f -s /usr/share/infodesk/infodesk /usr/bin/infodesk\n"
                "\n"
                "    # Migra configuracao e ID legado RustDesk -> InfoDesk se necessario\n"
                "    if [ ! -f /root/.config/infodesk/InfoDesk.toml ] && [ -f /root/.config/rustdesk/RustDesk.toml ]; then\n"
                "        mkdir -p /root/.config/infodesk\n"
                "        cp -a /root/.config/rustdesk/RustDesk.toml /root/.config/infodesk/InfoDesk.toml\n"
                "    fi\n"
                "\n"
                '    if [ "systemd" = "$INITSYS" ]; then\n'
                "        systemctl stop rustdesk >/dev/null 2>&1 || true\n"
                "        systemctl disable rustdesk >/dev/null 2>&1 || true\n"
                "        rm -f /etc/systemd/system/rustdesk.service /usr/lib/systemd/system/rustdesk.service /usr/lib/systemd/user/rustdesk.service >/dev/null 2>&1 || true\n"
                "        rm -f /etc/systemd/system/infodesk.service /usr/lib/systemd/system/infodesk.service /usr/lib/systemd/user/infodesk.service >/dev/null 2>&1 || true\n"
                "        mkdir -p /usr/lib/systemd/system/\n"
                "        cp /usr/share/infodesk/files/systemd/infodesk.service /usr/lib/systemd/system/infodesk.service\n"
                "        if [ -e /usr/bin/pkill ]; then\n"
                '            sed -i "s|pkill|/usr/bin/pkill|g" /usr/lib/systemd/system/infodesk.service\n'
                "        fi\n"
                "        systemctl daemon-reload\n"
                "        systemctl enable infodesk\n"
                "        systemctl start infodesk || true\n"
                "    fi\n"
                "\n"
                "    command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database /usr/share/applications >/dev/null 2>&1 || true\n"
                "    command -v gtk-update-icon-cache >/dev/null 2>&1 && gtk-update-icon-cache -q /usr/share/icons/hicolor >/dev/null 2>&1 || true\n"
                "fi\n"
                "exit 0\n"
            ),
            encoding="utf-8",
        )
        postinst.chmod(0o755)

        prerm = deb_dir / "prerm"
        prerm.write_text(
            (
                "#!/bin/bash\n"
                "set -e\n"
                "case $1 in\n"
                "    remove|upgrade)\n"
                "        INITSYS=$(ls -al /proc/1/exe | awk -F' ' '{print $NF}' | awk -F'/' '{print $NF}')\n"
                "        rm -f /usr/bin/infodesk\n"
                '        if [ "systemd" = "${INITSYS}" ]; then\n'
                "            systemctl stop infodesk >/dev/null 2>&1 || true\n"
                "            systemctl disable infodesk >/dev/null 2>&1 || true\n"
                "            rm -f /etc/systemd/system/infodesk.service /usr/lib/systemd/system/infodesk.service /usr/lib/systemd/user/infodesk.service >/dev/null 2>&1 || true\n"
                "        fi\n"
                "        ;;\n"
                "esac\n"
                "exit 0\n"
            ),
            encoding="utf-8",
        )
        prerm.chmod(0o755)

        postrm = deb_dir / "postrm"
        postrm.write_text(
            (
                "#!/bin/bash\n"
                "set -e\n"
                "case $1 in\n"
                "    purge)\n"
                "        rm -rf /root/.config/infodesk || true\n"
                "        ;;\n"
                "esac\n"
                "exit 0\n"
            ),
            encoding="utf-8",
        )
        postrm.chmod(0o755)
        print(f"OK [DEBIAN maintainer scripts] -> {deb_dir}")

    print("Branding InfoDesk aplicado com sucesso.")


if __name__ == "__main__":
    main()
