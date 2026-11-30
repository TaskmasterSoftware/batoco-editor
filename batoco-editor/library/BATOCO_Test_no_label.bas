# This is a modified test file from the ZXmakebas project which prompted the Batoco project
# it aims to demonstrate some of the extra features

#!basic-start:12
#!dfile:
#!dfile:   THIS IS A DEMO FILE FROM THE
#!dfile:         BATOCO PROJECT
#!dfile:
#!dfile:   THIS DEMONSTRATES THE USAGE
#!dfile:            OF THE
#!dfile:   PREPROCESSOR DFILE COMMAND

10 rem batoco demo

12 gosub 20
14 gosub 40
15 gosub 62
16 go sub 80

18 stop
#!machine:SPECTRUM,TIMEX,PLUS3
20 for f=usr "a"+7 to usr "u"+7 step 8
22 poke f,255
25 next f
27 let is48=1

#!machine:ZX81,LAMBDA1,LAMBDA2,ZX80
22 print "Wishing I was a Spectrum 48K with UDGs"
#!end-machine:


# init all attrs just in case
#!machine:SPECTRUM,TIMEX,PLUS3
30 border 7:paper 7:ink 7:bright 0:flash 0:cls

# check for 48k speccy or 48k mode. This is a pretty nasty way to do
# it, but seems to be the most sane way (from Basic at least).
32 print "\t"
35 if screen$(0,0)="S" then let is48=0
36 ink 0:print at 0,0;
#!end-machine:
#!machine:ZX81,LAMBDA1,ZX80
35 print "Wishing I was a Spectrum 48K with colours"
#!end-machine:
#!machine:LAMBDA2,NF300
32 POKE 12301,1
33 border 3
34 paper 3
35 ink 0
36 cls
37 print "I'm not a Spectrum, but I've colours"
#!end-machine:
38 return


#!machine:SPECTRUM,TIMEX,PLUS3
40 print ink 5;"\..\..\..\..\..\..\..\..\..\..\..\..\..\..\..\..\..\..\..\..\..\..\..\..\..\..\..\..\..\..\.."
50 print paper 5;"  {PAPER=3}Non-ASCII {red}chars {blu}in {mag}batoco's  "
55 print ink 5;"\''\''\''\''\''\''\''\''\''\''\''\''\''\''\''\''\''\''\''\''\''\''\''\''\''\''\''\''\''\''\''"
57 print
#!end-machine:

#!machine:ZX81,LAMBDA1,LAMBDA2,ZX80
40 print"\..\..\..\..\..\..\..\..\..\..\..\..\..\..\..\..\..\..\..\..\..\..\..\..\..\..\..\..\..\..\.."
50 print"  Non-ASCII chars in batoco's  "
55 print"\''\''\''\''\''\''\''\''\''\''\''\''\''\''\''\''\''\''\''\''\''\''\''\''\''\''\''\''\''\''\''"
57 print
#!end-machine:
59 return



#!machine:SPECTRUM,TIMEX,PLUS3

62 print "Here are the UDGs:"''
65 print ink 1;"\a\b\c\d\e\f\g\h\i\j\k\l\m\n\o\p\q\r\s";
68 if is48 then print ink 1;"\t\u";
69 print ''"(They should be underlined.)"
#!end-machine:
#!machine:ZX81,LAMBDA1,LAMBDA2,ZX80
64 Print "Poor old early machines didn't have UDGs :("
66 print "\%B\%u\%t\% \%w\%e\% \%d\%i\%d\% \%h\%a\%v\%e\% \%i\%n\%v\%e\%r\%t\%e\%d\% \%c\%h\%a\%r\%a\%c\%t\%e\%r\%s"
#!end-machine:
70 return


#              01234567890123456789012345678901

#!machine-not:ZX81,LAMBDA1,LAMBDA2,ZX80
80 print at 11,0;"The block graphics, first as listed by a for..next loop, then via batoco's escape sequences:"
82 ink 7
85 print at 15,0;
87 for f=128 to 143:print chr$(f);" ";:next f:print ''
90 print at 17,0;"\   \ ' \'  \'' \ . \ : \'. \': \.  \.' \:  \:' \.. \.: \:. \::"
# draw boxes around them to make it look less confusing
92 ink 1
94 for y=0 to 1
95 for x=0 to 15
97 plot x*16,55-y*16:draw 7,0:draw 0,-7:draw -7,0:draw 0,7
99 next x
100 next y
104 ink 0

106 print at 20,0;"And finally here's the copyright symbol (";ink 1;"\*";ink 0;") and pound sign (";ink 1;"`";ink 0;")."
#!end-machine:

#!machine:ZX81,LAMBDA1,LAMBDA2,ZX80,NF300
80 print "The block graphics via batoco's escape sequences:"
85 print "\  \' \ '\''\. \: \.'\:'"
90 print "And inverted:"
95 print "\::\.:\:.\..\':\ :\'.\ ."
#!end-machine:
#!machine:ZX81,ZX80

100 print "The pixelled graphics via batoco's escape sequences:"
105 print "\##\~~\,,"
110 print "And inverted:"
115 print "\@@\!!\;;"

#!end-machine:
#!machine:LAMBDA1,LAMBDA2,NF300
120 print "And lambda graphics via batoco's escape sequences:"
125 print "\!:\:>\<:\][\)(\##"
130 print "And inverted:"
135 print "\:!\>:\:<\[]\()\@@"
# Thank you Davide Barlotti for your PC81 video showing this code
140 print "And just to show off"
145 let A$="C6D2E3G3G6A2G03E3C6D2E3E3D3C3D12"
150 let n=1
155 tempo 30
160 music A$
165 let N=N+1
170 if N<3 then goto 160
175 if N>3 and N<6 then gosub 200
180 if N=6 then gosub 250
185 if N<6 then goto 40
190 stop
200 tempo 10
210 music A$
220 return
250 for i=1 to 3
260 tempo 25/i
270 music A$
280 next I
#!end-machine:
500 return