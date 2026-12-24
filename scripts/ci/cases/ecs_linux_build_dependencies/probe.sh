# Disposable fixture for Bash installers. Nothing on the host is mounted.
set -eu
cd /tmp
cat >install.sh
export PATH="/tmp:$PATH" DNF_CONF=/tmp/dnf.conf ZIP_MODE="$2" SOURCE="$1"
export ZIP_REQUIRES='libzip >= 0.11 libzip != 1.3.1 libzip != 1.7.0 libzip != 1.12 libzip != 1.12.0'
echo '[main]' >dnf.conf
if [[ $SOURCE == filtered ]]; then echo 'exclude=nginx' >>dnf.conf; fi
cp dnf.conf original
: >trace
cat >dnf <<'SH'
#!/bin/bash
case " $* " in
  *' --disableexclude'*|*' --setopt'*|*' config-manager '*) echo bypass >>trace; exit 1 ;;
  *' repolist '*) printf 'repo id   repo name\nbase      BaseOS\n'; exit 0 ;;
  *' list installed '*|*' list --installed '*) action=installed ;;
  *' list '*) action=list ;;
  *' install '*) action=install ;;
  *) echo unsupported >>trace; exit 1 ;;
esac
for name in "$@"; do
  case "$name" in
    nginx)
      echo "$action nginx" >>trace
      if [[ $action == installed ]]; then
        [[ -x nginx ]] || exit 1
        printf 'Installed Packages\nnginx.x86_64  1.28.0-1  @base\n'
        continue
      fi
      if [[ $SOURCE == filtered ]]; then
        echo 'All matches were filtered out by exclude filtering for argument: nginx' >&2
        exit 1
      fi
      if [[ $action == install ]]; then
        printf '#!/bin/bash\necho "nginx version: nginx/1.28.0" >&2\n' >nginx
        chmod +x nginx
      else
        echo 'Available Packages'
      fi
      echo 'nginx.x86_64  1.28.0-1  base' ;;
    libzip-devel)
      echo "$action libzip-devel" >>trace
      if [[ $action == installed ]]; then
        [[ -s installed ]] || exit 1
        printf 'Installed Packages\nlibzip-devel.x86_64  %s-1  @base\n' "$(cat installed)"
        continue
      fi
      if [[ $SOURCE == missing ]]; then echo 'No match for argument: libzip-devel' >&2; exit 1; fi
      version=1.10.1
      if [[ $SOURCE == incompatible ]]; then version=1.3.1; fi
      if [[ $action == install ]]; then
        echo "$version" >installed
        touch zip.h
      else
        echo 'Available Packages'
      fi
      echo "libzip-devel.x86_64  $version-1  base" ;;
    -*|"$DNF_CONF"|available|installed|install|list) ;;
    *) echo unsupported >>trace; exit 1 ;;
  esac
done
SH
cat >rpm <<'SH'
#!/bin/bash
case "$*" in
  "-q nginx") [[ -x nginx ]] && echo nginx-1.28.0-1.x86_64 && exit 0 ;;
  "-q libzip-devel") [[ -s installed ]] && echo "libzip-devel-$(cat installed)-1.x86_64" && exit 0 ;;
esac
exit 1
SH
cat >pkg-config <<'SH'
#!/bin/bash
if [[ ! -s installed ]]; then echo unavailable >>trace; exit 1; fi
case "$*" in
  '--modversion libzip') cat installed ;;
  '--variable=includedir libzip') echo /tmp ;;
  '--exists libzip') exit 0 ;;
  *--exists*"$ZIP_REQUIRES"*)
    if [[ $SOURCE == ready ]]; then echo compatible >>trace; exit 0; fi
    echo unavailable >>trace; exit 1 ;;
  *) exit 1 ;;
esac
SH
cat >configure <<'SH'
#!/bin/bash
echo "configure $*" >>trace
SH
chmod +x dnf rpm pkg-config configure
status=0
timeout -k 1 6 bash install.sh >out 2>&1 || status=$?
cmp -s original dnf.conf || echo bypass >>trace
echo "$status"
cat trace
echo '---'
head -c 4096 out
