#!/usr/bin/env bash
# TP3 - local security gate. Run it from the root of the uge-shop repository.
# It runs the same checks as the CI (.github/workflows/security.yml), counts the findings
# of each tool, prints a table and exits with 1 if at least one check has findings.
cd "$(git rev-parse --show-toplevel)" || exit 2
OUT=$(mktemp -d)
FAIL=0

count_json() { python3 -c "import json,sys; d=json.load(open(sys.argv[1])); print($2)" "$1" 2>/dev/null || echo "error"; }

# 1. secrets in the whole git history
gitleaks detect --source . --redact --no-banner --report-format json --report-path "$OUT/gitleaks.json" >/dev/null 2>&1
SECRETS=$(count_json "$OUT/gitleaks.json" "len(d)")

# 2. SAST with our own rules
semgrep --metrics=off --quiet --config rules/ --json -o "$OUT/semgrep.json" . >/dev/null 2>&1
SAST=$(count_json "$OUT/semgrep.json" "len(d['results'])")

# 3. known vulnerabilities in the dependencies
pip-audit -r requirements.txt --no-deps --disable-pip --format json -o "$OUT/pip-audit.json" >/dev/null 2>&1
DEPS=$(count_json "$OUT/pip-audit.json" "sum(len(x['vulns']) for x in d['dependencies'])")

# 4. Dockerfile
hadolint -f json Dockerfile > "$OUT/hadolint.json" 2>/dev/null
HADO=$(count_json "$OUT/hadolint.json" "len(d)")
checkov --skip-download --quiet -f Dockerfile --framework dockerfile -o json > "$OUT/ck-docker.json" 2>/dev/null
CKD=$(count_json "$OUT/ck-docker.json" "(d[0] if isinstance(d,list) else d)['summary']['failed']")

# 5. Kubernetes
checkov --skip-download --quiet -d k8s --framework kubernetes -o json > "$OUT/ck-k8s.json" 2>/dev/null
CKK=$(count_json "$OUT/ck-k8s.json" "(d[0] if isinstance(d,list) else d)['summary']['failed']")

printf '%-32s %s\n' "Check" "Findings"
printf '%-32s %s\n' "gitleaks (secrets, history)" "$SECRETS"
printf '%-32s %s\n' "semgrep (rules/)" "$SAST"
printf '%-32s %s\n' "pip-audit (vulnerabilities)" "$DEPS"
printf '%-32s %s\n' "hadolint (Dockerfile)" "$HADO"
printf '%-32s %s\n' "checkov Dockerfile (failed)" "$CKD"
printf '%-32s %s\n' "checkov Kubernetes (failed)" "$CKK"

for n in "$SECRETS" "$SAST" "$DEPS" "$HADO" "$CKD" "$CKK"; do
  [ "$n" = "0" ] || FAIL=1
done
rm -rf "$OUT"
if [ "$FAIL" = 0 ]; then echo "GATE: PASS"; else echo "GATE: FAIL"; fi
exit $FAIL
