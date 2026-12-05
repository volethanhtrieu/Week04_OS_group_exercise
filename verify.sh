#!/usr/bin/env bash
# Kiem tra nhanh tinh dung dan: moi so luong thread phai cho cung checksum.
# Cach dung: ./verify.sh [N]    (mac dinh N=65, checksum chuan 09284bcb8d0d3932)
set -euo pipefail
cd "$(dirname "$0")"
make -s

N="${1:-65}"
EXPECTED=""
[ "$N" = "65" ] && EXPECTED="09284bcb8d0d3932"

ref=$(./matmul "$N" 1 | awk -F= '/^checksum=/{print $2}')
echo "N=$N  checksum (1 thread) = $ref"
if [ -n "$EXPECTED" ] && [ "$ref" != "$EXPECTED" ]; then
    echo "ERROR: sequential checksum differs from the reference value $EXPECTED"; exit 1
fi

ok=1
for t in 2 3 4 5 7 8 16 32; do
    [ "$t" -gt "$N" ] && continue
    cs=$(./matmul "$N" "$t" | awk -F= '/^checksum=/{print $2}')
    if [ "$cs" = "$ref" ]; then mark="OK"; else mark="MISMATCH"; ok=0; fi
    printf "  threads=%-2s checksum=%s  %s\n" "$t" "$cs" "$mark"
done

if [ "$ok" = 1 ]; then echo "=> All checksums MATCH."; else echo "=> Some checksums DO NOT match!"; exit 1; fi
