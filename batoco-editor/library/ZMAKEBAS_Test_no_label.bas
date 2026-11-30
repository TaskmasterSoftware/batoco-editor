# (for Emacs) -*- indented-text -*-

# this is a label-using version of `demo.bas', which shows how much
# nicer it is not to have to deal with line numbers. :-)


10 rem zmakebas demo

12 gosub 20
14 gosub 40
15 gosub 62
16 go sub 80

18 stop
20 for f=usr "a"+7 to usr "u"+7 step 8
22 poke f,255
25 next f
27 let is48=1

# init all attrs just in case
30 border 7:paper 7:ink 7:bright 0:flash 0:cls

# check for 48k speccy or 48k mode. This is a pretty nasty way to do
# it, but seems to be the most sane way (from Basic at least).
32 print "\t"
35 if screen$(0,0)="S" then let is48=0
36 ink 0:print at 0,0;
38 return


40 print ink 5;"\..\..\..\..\..\..\..\..\..\..\..\..\..\..\..\..\..\..\..\..\..\..\..\..\..\..\..\..\..\..\.."
50 print paper 5;"  Non-ASCII chars in zmakebas  "
55 print ink 5;"\''\''\''\''\''\''\''\''\''\''\''\''\''\''\''\''\''\''\''\''\''\''\''\''\''\''\''\''\''\''\''"
57 print
59 return



62 print "Here are the UDGs:"''
65 print ink 1;"\a\b\c\d\e\f\g\h\i\j\k\l\m\n\o\p\q\r\s";
68 if is48 then print ink 1;"\t\u";
69 print ''"(They should be underlined.)"
70 return


#              01234567890123456789012345678901
80 print at 11,0;"The block graphics, first as listed by a for..next loop, then via zmakebas's escape sequences:"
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
107 return