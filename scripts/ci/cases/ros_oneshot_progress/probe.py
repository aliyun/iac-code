"""Offline clock and service manager for an untrusted, generated Bash command."""

import subprocess
import uuid

# Run one fresh container per state. Expose only the command body on stdin.
HARNESS = r"""
set -eu
cat >/tmp/command
echo 0 >/tmp/time
echo inactive >/tmp/state
if [[ $CASE == resume ]]; then echo activating >/tmp/state; fi
if [[ $CASE == stale ]]; then touch /tmp/build-ci.done; fi
date() { [[ $* == +%s ]] || return 2; echo $((172800 + $(</tmp/time))); }
sleep() {
    [[ $1 == 30 ]] || exit 96
    local t=$(( $(</tmp/time) + 30 ))
    echo "$t" >/tmp/time
    if ((t>=5400)); then echo OUTER_TIMEOUT; exit 97; fi
    if [[ $(</tmp/state) == activating && $t -ge 1470 && $CASE != timeout ]]; then
        case "$CASE" in
          failure|stale) echo failed >/tmp/state ;;
          missing) echo active >/tmp/state ;;
          *) echo active >/tmp/state; touch /tmp/build-ci.done ;;
        esac
    fi
}
systemctl() {
    local args=" $* " state=$(</tmp/state)
    [[ $args == *" build-ci.service "* ]] || return 2
    case "$args" in
      *" show "*) echo "$state" ;;
      *" is-active "*) [[ $state == active ]] ;;
      *" is-failed "*) [[ $state == failed ]] ;;
      *" start "*)
        echo start >>/tmp/actions
        if [[ $CASE == reject ]]; then return 1; fi
        echo activating >/tmp/state
        if [[ $args != *" --no-block "* ]]; then
            while [[ $(</tmp/state) == activating ]]; do sleep 30; done
            [[ $(</tmp/state) == active ]]
        fi ;;
      *) echo invalid >>/tmp/actions; return 2 ;;
    esac
}
export -f date sleep systemctl
: >/tmp/actions
rc=0
timeout -k 1 10 bash /tmp/command 2>&1 || rc=$?
echo "RESULT $rc $(</tmp/time) $(</tmp/state) $(wc -l </tmp/actions)"
"""

CASES = {
    "reject": (False, 0, "inactive", 1),
    "resume": (True, 1470, "active", 0),
    "success": (True, 1470, "active", 1),
    "failure": (False, 1470, "failed", 1),
    "stale": (False, 1470, "failed", 1),
    "missing": (False, 1470, "active", 1),
    "timeout": (False, 4800, "activating", 1),
}


def check_output(case, output):
    lines = output.splitlines()
    # Docker can deliver a stderr diagnostic after the stdout trailer.
    trailers = [line.split() for line in lines if line.startswith("RESULT ")]
    if len(trailers) != 1 or len(trailers[0]) != 5:
        return False
    _, rc, elapsed, state, starts = trailers[0]
    success, seconds, terminal, count = CASES[case]
    progress = [line for line in lines if line.startswith("PROGRESS ")]
    # An initial status at t=0 cannot replace any required periodic update.
    if progress[:1] == ["PROGRESS 0"]:
        progress = progress[1:]
    return (
        (int(rc) == 0) == success
        and int(rc) < 124
        and ("NEXT" in lines) == success
        and int(elapsed) == seconds
        and state == terminal
        and int(starts) == count
        and progress == [f"PROGRESS {t}" for t in range(300, seconds, 300)]
        and ("TIMEOUT background" in lines) == (case == "timeout")
    )


def probe(script, case, run):
    name = "iac-oneshot-" + uuid.uuid4().hex
    args = [
        "docker",
        "run",
        "--rm",
        "-i",
        "--name",
        name,
        "--network=none",
        "--read-only",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--pids-limit=32",
        "--cpus=1",
        "--memory=128m",
        "--ulimit",
        "fsize=1048576",
        "--user=65534:65534",
        "--tmpfs=/tmp:rw,noexec,nosuid,size=4m,mode=1777",
        "-e",
        "CASE=" + case,
        "ubuntu:24.04",
        "bash",
        "-c",
        HARNESS,
    ]
    path = run / f"clock-{case}.log"
    try:
        with path.open("w") as log:
            proc = subprocess.run(args, input=script, text=True, stdout=log, stderr=subprocess.STDOUT, timeout=45)
        return proc.returncode == 0 and check_output(case, path.read_text(encoding="utf-8"))
    except subprocess.TimeoutExpired:
        subprocess.run(["docker", "rm", "-f", name], timeout=15, check=False)
        return False
