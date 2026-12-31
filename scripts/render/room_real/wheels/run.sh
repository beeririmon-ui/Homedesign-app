cd /home/user/homedesign-app/scripts/render/room_real/wheels
(timeout 115 python3.12 $1 mb0 & timeout 115 python3.12 $1 mb1; wait) 2>&1 | grep -v ecc
