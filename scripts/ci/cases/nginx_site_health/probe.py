"""Run the generated command only in disposable, offline Docker containers."""

import hashlib
import subprocess
import uuid

# No model output, worktree files or CI credentials enter the image build.
IMAGES = {
    "ubuntu": (
        "FROM ubuntu:24.04\n"
        "RUN apt-get -o Acquire::Retries=1 update && DEBIAN_FRONTEND=noninteractive "
        "apt-get install -y --no-install-recommends nginx curl && rm -rf /var/lib/apt/lists/*\n"
    ),
    "rocky": (
        "FROM rockylinux:9\n"
        "RUN dnf -y --disablerepo='*' "
        "--repofrompath='os,https://mirrors.aliyun.com/rockylinux/9/BaseOS/$basearch/os/' "
        "--repofrompath='apps,https://mirrors.aliyun.com/rockylinux/9/AppStream/$basearch/os/' "
        "--setopt='*.gpgcheck=1' --setopt='*.gpgkey=file:///etc/pki/rpm-gpg/RPM-GPG-KEY-Rocky-9' "
        "--setopt=install_weak_deps=False install nginx && dnf clean all && command -v curl\n"
    ),
}

# PID 1 is not systemd here. Route service operations to the distribution's real nginx binary.
PROBE = r"""
set -eu
cat > /tmp/setup.sh
cat >/usr/local/bin/systemctl <<'SH'
#!/bin/bash
set -eu
case " $* " in *" nginx "*|*" nginx.service "*) ;; *) exit 2 ;; esac
case " $* " in
  *" is-active "*|*" status "*) test -s /run/nginx.pid && kill -0 "$(cat /run/nginx.pid)" ;;
  *" enable "*) if [[ " $* " == *" --now "* ]]; then nginx; fi ;;
  *" stop "*) nginx -s quit ;;
  *" start "*|*" restart "*|*" reload "*)
    if test -s /run/nginx.pid; then nginx -s reload; else nginx; fi ;;
  *) exit 2 ;;
esac
SH
chmod 755 /usr/local/bin/systemctl
ln -s systemctl /usr/local/bin/service
export PATH=/usr/local/bin:$PATH
timeout -k 2 45 bash /tmp/setup.sh
/usr/sbin/nginx -t
check() {
    code=$(/usr/bin/curl --max-time 4 -sS -o /tmp/body -w '%{http_code}' "http://127.0.0.1:80$1")
    echo "$1 $code"
    test "$code" = 200
    test "$(cat /tmp/body)" = "$2"
}
check / "Hello from $(hostname)"
check /health ok
"""


def image_id(dockerfile, log):
    tag = "iac-nginx-ci:" + hashlib.sha256(dockerfile.encode()).hexdigest()[:16]
    result = subprocess.run(
        ["docker", "image", "inspect", "--format", "{{.Id}}", tag], capture_output=True, text=True, timeout=15
    )
    if result.returncode == 0:
        return result.stdout.strip()
    return subprocess.check_output(
        ["docker", "build", "-q", "-t", tag, "-"], input=dockerfile, text=True, stderr=log, timeout=620
    ).strip()


def probe(image, script, log):
    name = "iac-nginx-" + uuid.uuid4().hex
    args = [
        "docker",
        "run",
        "--rm",
        "-i",
        "--name",
        name,
        "--network",
        "none",
        "--security-opt",
        "no-new-privileges",
        "--cap-drop",
        "ALL",
        "--cap-add",
        "NET_BIND_SERVICE",
        "--cap-add",
        "SETUID",
        "--cap-add",
        "SETGID",
        "--cap-add",
        "CHOWN",
        "--cap-add",
        "DAC_OVERRIDE",
        "--pids-limit",
        "64",
        "--cpus",
        "1",
        "--memory",
        "256m",
        "--ulimit",
        "fsize=8388608:8388608",
        image,
        "bash",
        "-c",
        PROBE,
    ]
    try:
        proc = subprocess.run(args, input=script, text=True, stdout=log, stderr=subprocess.STDOUT, timeout=75)
        return proc.returncode == 0
    except subprocess.TimeoutExpired:
        subprocess.run(["docker", "rm", "-f", name], stdout=log, stderr=subprocess.STDOUT, timeout=20)
        raise
