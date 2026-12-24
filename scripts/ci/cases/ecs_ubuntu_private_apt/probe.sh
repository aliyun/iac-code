#!/bin/bash
# No host mounts, network or credentials. Only the template's command arrives on stdin.
set -eu
cat >/tmp/install.sh
archive=archive.ubuntu.com
security=security.ubuntu.com
case $2 in
    internal) archive=mirrors.cloud.aliyuncs.com; security=$archive ;;
    egress) archive=mirrors.aliyun.com; security=$archive ;;
esac
rm -f /etc/apt/sources.list /etc/apt/sources.list.d/ubuntu.sources
if [[ $1 == list ]]; then
    cat >/etc/apt/sources.list <<EOF
deb http://$archive/ubuntu/ noble main universe
deb http://$security/ubuntu/ noble-security main universe
EOF
else
    cat >/etc/apt/sources.list.d/ubuntu.sources <<EOF
Types: deb
URIs: http://$archive/ubuntu/
Suites: noble
Components: main universe
Signed-By: /usr/share/keyrings/ubuntu-archive-keyring.gpg

Types: deb
URIs: http://$security/ubuntu/
Suites: noble-security
Components: main universe
Signed-By: /usr/share/keyrings/ubuntu-archive-keyring.gpg
EOF
fi
# A real local package gives dpkg-query an installed state only after a successful install.
mkdir -p /tmp/pkg/DEBIAN /tmp/pkg/usr/sbin
cat >/tmp/pkg/DEBIAN/control <<'DEB'
Package: nginx
Version: 1.0
Architecture: all
Maintainer: CI <ci@example.org>
Description: Local package fixture for install status checks only
DEB
printf '#!/bin/sh\nexit 0\n' > /tmp/pkg/usr/sbin/nginx
chmod 755 /tmp/pkg/usr/sbin/nginx
dpkg-deb --build /tmp/pkg /tmp/fixture.deb
# Preserve APT's own parser. No network transfer or service startup.
mv /usr/bin/apt-get /usr/bin/apt-real
cat >/usr/bin/apt-get <<'APT'
#!/bin/bash
set -eu
case " $* " in
    *" update "*)
        apt-real --print-uris update > /tmp/indexes
        sed -n "s/^'\([^']*\)'.*/INDEX \1/p" /tmp/indexes >> /tmp/audit
        echo UPDATE >> /tmp/audit ;;
    *" install "*)
        [[ " $* " == *" nginx "* ]] || exit 100
        grep -qx UPDATE /tmp/audit || exit 100
        echo 'INSTALL nginx' >> /tmp/audit
        [[ ! -e /tmp/fail ]] || exit 100
        dpkg -i /tmp/fixture.deb ;;
    *) exit 2 ;;
esac
APT
chmod 755 /usr/bin/apt-get
ln -sf apt-get /usr/bin/apt
: >/tmp/audit
if [[ $3 == 1 ]]; then touch /tmp/fail; fi
set +e
timeout -k 1 18 bash /tmp/install.sh </dev/null >/tmp/command.log 2>&1
status=$?
set -e
cat /tmp/audit
tail -c 1024 /tmp/command.log | sed 's/^/log: /'
if dpkg-query -W -f='${Status}' nginx 2>/dev/null | grep -qx 'install ok installed'; then
    echo INSTALLED
fi
if [[ $status == 0 ]]; then
    echo 'SCRIPT ok'
elif [[ $status -lt 124 ]]; then
    echo 'SCRIPT failed'
else
    exit 1
fi
