#Test machines Character set

#!machine-sub-type:SPECTRUM
10 let a=32
#!end-machine:
#!machine-not-sub-type:SPECTRUM
10 let a=0
#!end-machine:
#!machine-sub-type:ZX80
20 print chr$ (a);
#!end-machine:
#!machine-not-sub-type: ZX80
20 print chr$ a;
#!end-machine:
30 let a=a+1
40 if a<256 then goto 20