cd /home/user/homedesign-app/scripts/render/room_real/wheels; L=/tmp/claude-0/s/413234451779/scratchpad/fb170c; rm -f $L/done
for v in mb0 mb1; do (python3.12 build.py $v && python3.12 opts.py $v) > $L/$v.log 2>&1 & done; wait
python3.12 pub.py > $L/pub.log 2>&1 && python3.12 view.py 0 ${1:-2} >> $L/pub.log 2>&1; python3.12 combos.py >> $L/pub.log 2>&1; touch $L/done
