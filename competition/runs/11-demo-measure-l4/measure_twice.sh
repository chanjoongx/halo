#!/bin/bash
# Two cold starts on the L4 server: A fills vLLM's compile cache on the Volume, B reads it.
cd /c/dev/halo-submission/halo-private
M="env MODAL_PROFILE=halo TZ=KST-9 PYTHONUTF8=1 .venv/Scripts/python.exe -m modal"
PY=../scratch/11/venv-space/Scripts/python.exe
URL=https://chanjoongx-halo--toolworlds-demo-serve.us-east.modal.run
wait_zero() {
  for i in $(seq 1 80); do
    n=$($M container list --json 2>/dev/null | grep -c '"toolworlds-demo"')
    [ "$n" = "0" ] && { echo "zero at $(date -u +%T)"; return; }
    sleep 15
  done
  echo "still running at $(date -u +%T)"
}
for tag in a b; do
  wait_zero
  timeout 900 $M app logs toolworlds-demo > ../scratch/11/l4-server-$tag.log 2>&1 &
  echo "start $(date -u +%T)" > ../scratch/11/measure-l4-$tag.log
  if [ $tag = a ]; then specs="hotel:open:11 lab:permitted:12"; else specs="publishing:blocked:21 hotel:standing_indirect:22 lab:drawn from the seed:23"; fi
  if [ $tag = a ]; then $PY -X utf8 ../scratch/11/demo-measure.py ../scratch/11/space-local ../scratch/11/demo-server.key $URL 2 "hotel:open:11" "lab:permitted:12" >> ../scratch/11/measure-l4-$tag.log 2>&1
  else $PY -X utf8 ../scratch/11/demo-measure.py ../scratch/11/space-local ../scratch/11/demo-server.key $URL 3 "publishing:blocked:21" "hotel:standing_indirect:22" "lab:drawn from the seed:23" >> ../scratch/11/measure-l4-$tag.log 2>&1; fi
  echo "end $(date -u +%T)" >> ../scratch/11/measure-l4-$tag.log
  sleep 5
done
wait
echo done
