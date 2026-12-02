#!/usr/bin/env bash
set -eu
source profiling/scripts/site.sh
export P8_CARAVEL=${P8_CARAVEL:-/tmp/p8-caravel} P8_RUN=${P8_RUN:-/tmp/p8-run}
for spec in 'vccd 52-55' 'vccd2 56-59';do
 (
 read -r SUPPLY cpus <<<"$spec";export SUPPLY P7_WORKERS=4
 for mode in stock direct stateless shared flatline csr projected adaptive direct-cert csr-cert;do
  export P7_MODE=${mode%-cert}
  unset P8_CERT
  binary=${P8_BUILD:-/tmp/p8-build}/openroad
  if [[ $mode == stock ]];then binary=$OR_BIN;fi
  if [[ $mode == *-cert ]];then
   export P8_CERT=1;binary=${P8_CERT_BUILD:-/tmp/p8-cert}/openroad
   while [[ ! -x "$binary" ]];do sleep 3;done
  fi
  wd="$P8_RUN/caravel/$SUPPLY/$mode";mkdir -p "$wd"
  (cd "$wd"; /usr/bin/time -f '%e %U %S %P %M' -o usage taskset -c "$cpus" "$binary" -no_init -threads 4 -exit "$STUDY/phase8/benchmarks/caravel.tcl" >stdout 2>&1 && exit 1
   rg -q 'PSM-0069' stdout && test -s errors.rpt && sha256sum errors.rpt >marker.sha256)
 done
 )&
done
wait
