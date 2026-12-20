# V2 refusal review

The [frozen sample](../tests/corpus/v2.jsonl) produced 64 wrong refusals before review. The following review uses one-based line numbers. Outputs are the observed results after changes, never replacement expectations. Exact means text agreement only. See [the evaluation](CORPUS.md#independent-v2).

## Evidence

Checked every target provider in the new release routes against the saved package lists below. Hashes identify the local JSON snapshots used for these checks. The ZIP omits the full repository indexes. Live Fedora 44 repoquery also returned the initial 20 Fedora names. Tumbleweed zypper info returned which 2.25-1.4 and qemu-tools 11.1.3-1.3. The Fedora NSIS check changed one provider. Installing mingw64-nsis alone caused makensis to fail at initialization. Installing mingw32-nsis provided /usr/share/nsis/Stubs/zlib-x86-unicode and compiled a minimal installer with an empty section. The compiler worked again after adding mingw64-nsis. Keep case 169 as a warned difference. We also checked the provider groups with Pacman print mode, Debian APT simulation, Tumbleweed dry-run and Alpine 3.23 APK simulation. The Alpine 3.25 check was index-only. Zypper skipped file conflict checks for 31 undownloaded packages. The initial Fedora group passed DNF transaction test mode before the separate NSIS correction. These checks covered dependencies without validating every installation. Package presence alone does not verify application behavior, plugins, service activation or ABI compatibility.

| Release | Index names | SHA-256 |
| --- | ---: | --- |
| debian-13 | 69868 | `9ae27181418cb7c18c350a2061095b99beab8e9c6c2816257064f2de9b3d6f19` |
| arch | 15808 | `24bdc28cc046e21c46528e13b783107aec16d35f2b927961520423bd6b52b921` |
| fedora-44 | 67430 | `eb308c07e2d3ccfe4d3fd5f839bac36528415febe2df8bdc66892c2e4d6bfb93` |
| tumbleweed | 52919 | `2f5847c681bb63e633e8348a2efb5e1535ee038299750c6bf8b7cf46f3cc0d57` |
| alpine-3.25 | 28639 | `5bc28a1c69c31c1449a11291603a5289956408fa51ed93ad7258e8bac5badf67` |

## Causes

61 missing providers, one version-shaped literal, two unverified compiler targets. Missing flags and unsupported syntax each accounted for zero of the 64. No version pin was relaxed. The libusb package name itself includes a version. A real pin remains blocked.

### Missing provider (61)

| Case | Source | Destination | Current result | Agreement |
| ---: | --- | --- | --- | --- |
| [15](https://github.com/k3s-io/k3s/blob/6687918864801a3f65a43fe919477d6a8419a884/.github/workflows/codeql.yml#L41) | `sudo apt-get install -y libseccomp-dev` | fedora-44 | `dnf install libseccomp-devel` | Exact |
| [26](https://github.com/redis/redis/blob/41eb2cb372fb7b90b72004f4fe455a0195823f59/.github/workflows/codecov.yml#L38) | `sudo apt-get install lcov` | fedora-44 | `dnf install lcov` | Exact |
| [27](https://github.com/redis/redis/blob/41eb2cb372fb7b90b72004f4fe455a0195823f59/.github/workflows/daily.yml#L1572) | `apt-get install -y gnupg2` | arch | `pacman -S --needed gnupg` | Exact |
| [31](https://github.com/tailscale/tailscale/blob/6f3a7a0da92249fbf42880a18bb4649567fda9cb/.github/workflows/test.yml#L169) | `sudo apt-get -y install qemu-user` | fedora-44 | `dnf install qemu-user` | Exact |
| [41](https://github.com/grpc/grpc/blob/9e14164cffe4786226366a991cb0974a9b86bb09/tools/dockerfile/grpc_artifact_manylinux2014_x64/Dockerfile#L24) | `yum -y install strace libyaml-devel` | debian-13 | `apt-get install strace libyaml-dev` | Exact |
| [46](https://github.com/opencv/opencv-python/blob/0d36dfe37d4a6a1903d7c6c9d6a3dd3d0fec9ec5/docker/manylinux1/Dockerfile_i686#L26) | `yum -y install zlib-devel` | debian-13 | `apt-get install zlib1g-dev` | Exact |
| [50](https://github.com/redis/redis/blob/41eb2cb372fb7b90b72004f4fe455a0195823f59/.github/workflows/daily.yml#L585) | `sudo apt-get install -y libzstd-dev` | arch | `pacman -S --needed zstd` | Exact |
| [65](https://github.com/redis/hiredis/blob/19a4db2a35f566e1d3f515b11d031020e090bd2f/.github/workflows/build.yml#L255) | `sudo apt-get install -y libssl-dev libevent-dev` | arch | `pacman -S --needed openssl libevent` | Exact |
| [68](https://github.com/microsoft/playwright/blob/e9e9edc4517c0c26113861c59b1a0708f7998671/utils/docker/Dockerfile.jammy#L27) | `apt-get install -y curl wget gpg ca-certificates` | fedora-44 | `dnf install curl wget2-wget gnupg2 ca-certificates` | Exact |
| [69](https://github.com/redis/hiredis/blob/19a4db2a35f566e1d3f515b11d031020e090bd2f/.github/workflows/build.yml#L77) | `dnf -y install openssl-devel cmake valgrind libevent-devel` | debian-13 | `apt-get install libssl-dev cmake valgrind libevent-dev` | Exact |
| [70](https://github.com/opencv/opencv-python/blob/0d36dfe37d4a6a1903d7c6c9d6a3dd3d0fec9ec5/docker/manylinux1/Dockerfile_i686#L37) | `yum install freetype-devel bzip2-devel zlib-devel -y` | debian-13 | `apt-get install libfreetype-dev libbz2-dev zlib1g-dev` | Exact |
| [71](https://github.com/erlang/otp/blob/d7a1f7dd393ae7aa3ff1c86885d73fc75220fc7a/.github/dockerfiles/Dockerfile.ubuntu-base#L40) | `apt-get install -y openjdk-11-jdk-headless` | arch | `pacman -S --needed jdk11-openjdk` | Exact |
| [76](https://github.com/nodejs/undici/blob/9d483e88cdae2e02afe1a963aab2e66ddbc18c68/test/fixtures/docker/dante/Dockerfile#L4) | `apk add --no-cache dante-server` | arch | `pacman -S --needed dante` | Exact |
| [77](https://github.com/typst/typst/blob/1af45c6794f447ea298468aaf4fe651997987d3d/Dockerfile#L6) | `apk add --no-cache clang lld` | arch | `pacman -S --needed clang lld` | Exact |
| [78](https://github.com/astral-sh/uv/blob/887c1d5cfb0ca6b7bc19ef71e40b333c46bffd47/.github/workflows/test-system.yml#L823) | `yum install tar gzip which -y` | fedora-44 | `dnf install tar gzip which` | Exact |
| [79](https://github.com/cli/cli/blob/c74e78b8edd6d50cc41e4db2be4865513e43ee9b/.github/workflows/copilot-setup-steps.yml#L53) | `sudo apt-get install -y -qq ffmpeg fonts-dejavu-core` | arch | `pacman -S --needed ffmpeg ttf-dejavu` | Exact |
| [80](https://github.com/pnpm/pnpm/blob/9bedf4cca5a71b95ad337e7c08f857814ea7b764/docker/Dockerfile.alpine#L15) | `apk add --no-cache ca-certificates curl libgcc libstdc++` | debian-13 | `apt-get install ca-certificates curl libgcc-s1 libstdc++6` | Exact |
| [81](https://github.com/redis/redis/blob/41eb2cb372fb7b90b72004f4fe455a0195823f59/.github/workflows/ci.yml#L153) | `dnf -y install which gcc make` | tumbleweed | `zypper install which gcc make` | Exact |
| [82](https://github.com/astral-sh/uv/blob/887c1d5cfb0ca6b7bc19ef71e40b333c46bffd47/.github/workflows/test-system.yml#L265) | `dnf install python3 python3-pip python3-devel which -y` | alpine-3.25 | `apk add python3 py3-pip python3-dev which` | Exact |
| [84](https://github.com/tailscale/tailscale/blob/6f3a7a0da92249fbf42880a18bb4649567fda9cb/.github/workflows/natlab-test.yml#L106) | `sudo apt-get install -y qemu-utils` | tumbleweed | `zypper install qemu-tools` | Exact |
| [122](https://github.com/bitcoin/bitcoin/blob/97d3e0c9f7b8ed07bfdcd0280d091edc077fec8c/src/qt/README.md#L95) | `sudo apt-get install qtcreator` | fedora-44 | `dnf install qt-creator` | Exact |
| [134](https://github.com/git-lfs/git-lfs/blob/70ab27b7190ed1ff46675cee08bcac90390f5072/CONTRIBUTING.md#L137) | `sudo yum install ruby-devel` | debian-13 | `apt-get install ruby-dev` | Exact |
| [142](https://github.com/libsdl-org/SDL/blob/c33a56404d798efd154986203736bce13d13b5e1/docs/README-linux.md#L72) | `sudo apt-get install evtest` | arch | `pacman -S --needed evtest` | Exact |
| [148](https://github.com/python/cpython/blob/b22b4179408846902c9ceec81fc1f111f9ebea2b/Doc/howto/instrumentation.rst#L39) | `yum install systemtap-sdt-devel` | debian-13 | `apt-get install systemtap-sdt-dev` | Exact |
| [149](https://github.com/python/cpython/blob/b22b4179408846902c9ceec81fc1f111f9ebea2b/Doc/using/unix.rst#L49) | `sudo dnf install python3-idle` | debian-13 | `apt-get install idle` | Exact |
| [150](https://github.com/python/cpython/blob/b22b4179408846902c9ceec81fc1f111f9ebea2b/Doc/using/unix.rst#L53) | `sudo zypper install python3-idle` | debian-13 | `apt-get install idle` | Exact |
| [151](https://github.com/python/cpython/blob/b22b4179408846902c9ceec81fc1f111f9ebea2b/Doc/using/unix.rst#L57) | `sudo apk add python3-idle` | debian-13 | `apt-get install idle` | Exact |
| [157](https://github.com/rust-lang/rust/blob/358236fa06f3cbe09a2bb6b02dc0812156bfc01e/compiler/rustc_codegen_gcc/Readme.md#L82) | `sudo apt install dejagnu` | fedora-44 | `dnf install dejagnu` | Exact |
| [158](https://github.com/rust-lang/rust/blob/358236fa06f3cbe09a2bb6b02dc0812156bfc01e/src/doc/rustc/src/platform-support/avr-none.md#L34) | `sudo apt-get install gcc-avr` | arch | `pacman -S --needed avr-gcc` | Exact |
| [165](https://github.com/apache/httpd/blob/7a9ca1555516d36e7fe505444b31456c624ff93e/docs/manual/images/README.md#L73) | `dnf install librsvg2-tools` | arch | `pacman -S --needed librsvg` | Exact |
| [166](https://github.com/apache/httpd/blob/7a9ca1555516d36e7fe505444b31456c624ff93e/docs/manual/images/README.md#L76) | `apt-get install librsvg2-bin` | fedora-44 | `dnf install librsvg2-tools` | Exact |
| [167](https://github.com/bitcoin/bitcoin/blob/97d3e0c9f7b8ed07bfdcd0280d091edc077fec8c/doc/INSTALL_linux.md#L21) | `sudo apt install libfontconfig1 libfreetype6` | fedora-44 | `dnf install fontconfig freetype` | Exact |
| [168](https://github.com/bitcoin/bitcoin/blob/97d3e0c9f7b8ed07bfdcd0280d091edc077fec8c/doc/INSTALL_linux.md#L26) | `sudo dnf install fontconfig freetype` | debian-13 | `apt-get install fontconfig libfreetype6` | Exact |
| [169](https://github.com/bitcoin/bitcoin/blob/97d3e0c9f7b8ed07bfdcd0280d091edc077fec8c/doc/build-windows.md#L39) | `apt install nsis` | fedora-44 | `dnf install mingw32-nsis` | Warned difference |
| [171](https://github.com/kubernetes/website/blob/5640fabcebed02ffda6888a31adb3e2a27e7ac1c/content/en/blog/_posts/2020/wsl2-dockerdesktop-k8s.md#L361) | `sudo apt install -y conntrack` | fedora-44 | `dnf install conntrack-tools` | Exact |
| [174](https://github.com/libsdl-org/SDL/blob/c33a56404d798efd154986203736bce13d13b5e1/src/hidapi/README.md#L188) | `sudo apt install libhidapi-dev` | fedora-44 | `dnf install hidapi-devel` | Exact |
| [175](https://github.com/mesonbuild/meson/blob/ad5d82af22d85c6de921fce816e5c114a3b5a19e/docs/markdown/Tutorial.md#L18) | `sudo apt install libgtk-3-dev` | fedora-44 | `dnf install gtk3-devel` | Exact |
| [176](https://github.com/neovim/neovim/blob/86abf25c47b176372b9dd4b91314e82b9abae701/INSTALL.md#L189) | `sudo pacman -S python-pynvim` | debian-13 | `apt-get install python3-pynvim` | Exact |
| [177](https://github.com/neovim/neovim/blob/86abf25c47b176372b9dd4b91314e82b9abae701/INSTALL.md#L221) | `sudo apt-get install python3-neovim` | arch | `pacman -S --needed python-pynvim` | Exact |
| [178](https://github.com/openssl/openssl/blob/9f08dad1be856454f2f0efa69ea1defeea26d00f/test/unit/README.md#L46) | `sudo apt-get install libcmocka-dev` | fedora-44 | `dnf install libcmocka-devel` | Exact |
| [179](https://github.com/python/cpython/blob/b22b4179408846902c9ceec81fc1f111f9ebea2b/Doc/using/unix.rst#L45) | `sudo apt install idle` | arch | `pacman -S --needed python tk` | Warned difference |
| [181](https://github.com/bitcoin/bitcoin/blob/97d3e0c9f7b8ed07bfdcd0280d091edc077fec8c/doc/developer-notes.md#L172) | `apt install clang-tidy clang` | arch | `pacman -S --needed clang` | Exact |
| [189](https://github.com/htop-dev/htop/blob/069c4dda0a630a5cf06be363700c63bba85ee7ab/README.md#L79) | `sudo dnf install ncurses-devel automake autoconf gcc` | debian-13 | `apt-get install libncurses-dev automake autoconf gcc` | Exact |
| [212](https://unix.stackexchange.com/questions/327804/how-to-create-a-darknet-tor-web-site-in-linux) | `sudo apt-get install tor` | arch | `pacman -S --needed tor` | Exact |
| [217](https://unix.stackexchange.com/questions/577379/how-can-i-install-debian-with-full-disk-encryption-and-a-custom-sized-swapfile) | `apt-get install plasma-desktop` | arch | `pacman -S --needed plasma-desktop` | Exact |
| [218](https://unix.stackexchange.com/questions/577379/how-can-i-install-debian-with-full-disk-encryption-and-a-custom-sized-swapfile) | `apt-get install sddm` | fedora-44 | `dnf install sddm` | Exact |
| [220](https://unix.stackexchange.com/questions/707670/getting-rid-of-the-following-packages-will-be-downgraded) | `sudo apt install xscreensaver` | arch | `pacman -S --needed xscreensaver` | Exact |
| [221](https://unix.stackexchange.com/questions/425290/understanding-suspicious-ssh-commands) | `yum install nmap` | debian-13 | `apt-get install nmap` | Exact |
| [224](https://unix.stackexchange.com/questions/225320/apt-get-doesnt-completely-uninstall-dependencies-which-it-has-installed) | `sudo apt-get remove tor` | arch | `pacman -R tor` | Exact |
| [231](https://unix.stackexchange.com/questions/159191/setup-kvm-on-a-wireless-interface-on-a-laptop-machine) | `apt-get install bridge-utils` | alpine-3.25 | `apk add bridge-utils` | Exact |
| [233](https://unix.stackexchange.com/questions/93908/sed-match-two-lines) | `apt-get install nmap` | arch | `pacman -S --needed nmap` | Exact |
| [236](https://unix.stackexchange.com/questions/727862/difference-between-mlocate-and-plocate) | `sudo apt install plocate` | arch | `pacman -S --needed plocate` | Exact |
| [238](https://unix.stackexchange.com/questions/590892/how-do-i-create-100-virtual-servers-for-testing) | `apt-get install -y parallel` | arch | `pacman -S --needed parallel` | Exact |
| [243](https://unix.stackexchange.com/questions/803343/how-can-i-make-sudo-apt-install-warn-me-that-im-about-to-pull-from-debian-unsta) | `sudo apt install virtualbox` | arch | `pacman -S --needed virtualbox` | Exact |
| [245](https://unix.stackexchange.com/questions/280195/how-to-install-octave-without-gui-in-ubuntu-16-04) | `apt-get install octave` | arch | `pacman -S --needed octave` | Exact |
| [248](https://unix.stackexchange.com/questions/594081/man-html-and-man-gxditview-exit-with-errors) | `sudo apt install groff` | arch | `pacman -S --needed groff` | Exact |
| [251](https://unix.stackexchange.com/questions/403583/how-to-enable-full-resolution-on-large-monitor-in-kde) | `apt-get install ruby-dev` | fedora-44 | `dnf install ruby-devel` | Exact |
| [261](https://unix.stackexchange.com/questions/433644/linux-mint-18-3-cinnamon-cannot-start-a-session) | `sudo apt-get install cinnamon` | arch | `pacman -S --needed cinnamon` | Exact |
| [266](https://unix.stackexchange.com/questions/36731/my-debian-menu-xml-is-missing) | `apt-get install xinit` | arch | `pacman -S --needed xorg-xinit` | Exact |
| [273](https://unix.stackexchange.com/questions/687594/how-to-get-the-hostname-and-ip-address-of-a-vm-using-qemu-guest-agent) | `sudo apt install qemu-guest-agent` | fedora-44 | `dnf install qemu-guest-agent` | Exact |
| [281](https://unix.stackexchange.com/questions/281674/how-to-install-rs-devtools-and-digitize) | `sudo apt-get install libcurl4-openssl-dev` | fedora-44 | `dnf install libcurl-devel` | Exact |

### Version-shaped literal (1)

| Case | Source | Destination | Current result | Agreement |
| ---: | --- | --- | --- | --- |
| [173](https://github.com/libsdl-org/SDL/blob/c33a56404d798efd154986203736bce13d13b5e1/src/hidapi/BUILD.md#L57) | `sudo apt install libusb-1.0-0-dev` | fedora-44 | `dnf install libusb1-devel` | Exact |

### Other, compiler target (2)

| Case | Source | Destination | Current result | Agreement |
| ---: | --- | --- | --- | --- |
| [75](https://github.com/nushell/nushell/blob/c1634abbd0d5100c5669e6042cd40f2242ea5002/.github/workflows/release-pkg.nu#L67) | `sudo apt-get install gcc-aarch64-linux-gnu -y` | fedora-44 | `UNKNOWN_PACKAGE` | Wrong refusal |
| [83](https://github.com/astral-sh/uv/blob/887c1d5cfb0ca6b7bc19ef71e40b333c46bffd47/.github/workflows/build-dev-binaries.yml#L110) | `sudo apt-get install gcc-arm-linux-gnueabihf` | fedora-44 | `UNKNOWN_PACKAGE` | Wrong refusal |

[Fedora](https://packages.fedoraproject.org/pkgs/cross-gcc/gcc-aarch64-linux-gnu/) limits its cross compilers to kernel builds. Case 83 also specifies the hard-float userspace ABI. Neither requested toolchain is established. Keep both refusals. For case 179, [Arch Python](https://archlinux.org/packages/core/x86_64/python/) needs optional Tk for IDLE. Python alone would be an incomplete GUI install. The additional package is a warned difference.
