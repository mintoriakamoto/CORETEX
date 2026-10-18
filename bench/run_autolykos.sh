#!/bin/bash
cd /home/nitro/coins/miners/SRBMiner-Multi-3-7-6
timeout 300 script -qec "./SRBMiner-MULTI --algorithm autolykos2 --pool erg.2miners.com:8888 --wallet f263NZPYyKSCR2t33YQWjvfnPMBLQoQv2hjPffzRJufn9n5KaKfx --password x --disable-cpu" /dev/null 2>&1 \
  | tr -d '\r' | sed -E 's/\x1b\[[0-9;]*[A-Za-z]//g' > /home/nitro/coretex/results/srb_autolykos2.log
echo DONE_AUTOLYKOS >> /home/nitro/coretex/results/srb_autolykos2.log
