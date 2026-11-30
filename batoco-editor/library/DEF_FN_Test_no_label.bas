10 REM DEF FN examples
20 REM taken from https://scratchpad.fandom.com/wiki/DEF_FN

30 REM AND(posint8,posint8): depends on FN v() and FN e(a,0 or 1)
40 DEF FN A(x,y)=(128 AND INT (x/128)+INT (y/128)=2)+(64 AND INT (FN V(x,128)/64)+INT (FN V(x,128)/64)=2)+ (32 AND INT (FN V(FN V(x,128),64)/32)+INT (FN V(FN V(y,128),64)/32)=2)+(16 AND INT (FN V(FN V(FN V(x,128),64),32)/16)+INT (FN V(FN V(FN V(y,128),64),32)/16)=2)+(8 AND INT (FN V(FN V(FN V(FN V(x,128),64),32),16)/8)+INT (FN V(FN V(FN V(FN V(y,128),64),32),16)/8)=2)+(4 AND INT (FN V(FN V(FN V(FN V(FN V(x,128),64),32),16),8)/4)+INT (FN V(FN V(FN V(FN V(FN V(y,128),64),32),16),8)/4)=2)+(2 AND INT (FN V(FN V(FN V(FN V(FN V(FN V(x,128),64),32),16),8),4)/2)+INT (FN V(FN V(FN V(FN V(FN V(FN V(y,128),64),32),16),8),4)/2)=2)+(1 AND FN e(x,1)+FN e(y,1)=2)

50 REM BIN(string)
60 DEF FN B(b$)=VAL(CHR$ 196+b$)

70 REM BIN$(posint8) : depends on FN v() and FN e(a,0 or 1)
80 DEF FN B$(b)=STR$ INT (b/128)+STR$ INT (FN V(b,128)/64)+STR$ INT (FN V(FN V(b,128),64)/32)+STR$ INT (FN V(FN V(FN V(b,128),64),32)/16)+STR$ INT (FN V(FN V(FN V(FN V(b,128),64),32),16)/8)+STR$ INT (FN V(FN V(FN V(FN V(FN V(b,128),64),32),16),8)/4)+STR$ INT (FN V(FN V(FN V(FN V(FN V(FN V(b,128),64),32),16),8),4)/2)+STR$ e(b,1)

90 REM CHAR$(posint16)
100 DEF FN C$(n)=CHR$ INT (n/256)+CHR$ (n-INT (n/256)*256)

110 REM DEC(hex4$)
120 DEF FN D(h$)=(CODE h$(1)-48-7*(h$(1)>"9"))*4096+(CODE h$(2)-48-7*(h$(2)>"9"))*256+(CODE h$(3)-48-7*(h$(3)>"9"))*16+CODE h$(4)-48-7*(h$(4)>"9")

130 REM DEG(number)
140 DEF FN G(n)=n/PI*180

150 REM DPEEK(address)
160 DEF FN P(a)=PEEK a+256*PEEK (a+1)

170 REM The companion DPOKE command can be implemented as follows:

180 REM POKE address,number-INT(number/256)*256:POKE address+1,INT(number/256)

190 REM EVEN(number, 0 or 1) ( or ODD(number, 0 or 1) )
200 DEF FN e(a,b)=((a/2 = INT(a/2)) AND NOT b)+((a/2<>INT(a/2)) AND b)

210 REM FREE()
220 DEF FN F()=65536-USR 7962

230 REM or if you're using a custom ROM which doesn't have the free-mem routine:

240 REM DEF FN F()=(PEEK 23731*256)+PEEK 23730-((PEEK 23654*256)+PEEK 23653)-110

250 REM HEX$(posint16): depends on FN v()
260 DEF FN H$(n)=CHR$ (INT (n/4096)+7*(INT (n/4096)>9)+48)+CHR$ (INT (FN V(n,4096)/256)+7*(INT (FN V(n,4096)/256)>9)+48)+CHR$ (INT (FN V(FN V(n,4096),256)/16)+7*(INT (FN V(FN V(n,4096),256)/16)>9)+48)+CHR$ ((FN V(FN V(FN V(n,4096),256),16))+7*(INT FN V(FN V(FN V(n,4096),256),16)>9)+48)

270 REM ITEM()
280 DEF FN T()=(1 AND PEEK (1+FN P(23639))=34)+(2 AND PEEK (FN P(23639))>13 AND PEEK (1+FN P(23639))>34)

290 REM LEFT$(string,number)
300 DEF FN L$(s$,l)=S$( TO l)

310 REM LOWER$(string1)
320 DEF FN W$(l$)=CHR$ ((CODE l$)+(32 AND CODE l$>64 AND CODE l$<92))

330 REM MAX(number,number)
340 DEF FN M(x,y)=(x+y+ABS (x-y))/2

350 REM MAX$(string,string)
360 DEF FN A$(x$,y$)=(x$ AND x$>y$)+(y$ AND y$>=x$)

370 REM MID$(string,number,number)
380 DEF FN M$(s$,s,l)=s$(s TO s-1+l)

390 REM MIN(number,number)
400 DEF FN Q(x,y)=(x+y-ABS (x+y))/2

410 REM MIN$(string,string)
420 DEF FN Q$(x$,y$)=(x$ AND x$<y$)+(y$ AND y$<=x$)

430 REM MOD(number,number)
440 DEF FN V(x,y)=x-y*INT (x/y)

450 REM NOT(posint8): depends on FN v()
460 DEF FN N(n)=(128 AND ABS (INT (n/128)-1))+(64 AND ABS (INT (FN V(n,128)/64)-1))+(32 AND ABS (INT (FN V(FN V(n,128),64)/32)-1))+(16 AND ABS (INT (FN V(FN V(FN V(n,128),64),32)/16)-1))+(8 AND ABS (INT (FN V(FN V(FN V(FN V(n,128),64),32),16)/8)-1))+(4 AND ABS (INT (FN V(FN V(FN V(FN V(FN V(n,128),64),32),16),8)/4)-1))+(2 AND ABS (INT (FN V(FN V(FN V(FN V(FN V(FN V(n,128),64),32),16),8),4)/2)-1))+(1 AND ABS (INT (FN V(FN V(FN V(FN V(FN V(FN V(FN V(n,128),64),32),16),8),4),2)-1))

470 REM NUMBER(string2)
480 DEF FN U(c$)=256*CODE c$(1)+CODE c$(2)

490 REM OR(posint8,posint8): depends on FN v()
500 DEF FN O(x,y)=(128 AND INT ((x/128) OR INT (y/128)=1))+(64 AND INT ((FN V(x,128)/64) OR INT (FN V(x,128)/64)=1))+(32 AND INT ((FN V(FN V(x,128),64)/32) OR INT (FN V(FN V(y,128),64)/32)=1))+(16 AND INT ((FN V(FN V(FN V(x,128),64),32)/16) OR INT (FN V(FN V(FN V(y,128),64),32)/16)=1))+(8 AND INT ((FN V(FN V(FN V(FN V(x,128),64),32),16)/8) OR INT (FN V(FN V(FN V(FN V(y,128),64),32),16)/8)=1))+(4 AND INT ((FN V(FN V(FN V(FN V(FN V(x,128),64),32),16),8)/4) OR INT (FN V(FN V(FN V(FN V(FN V(y,128),64),32),16),8)/4)=1))+(2 AND INT ((FN V(FN V(FN V(FN V(FN V(FN V(x,128),64),32),16),8),4)/2) OR INT (FN V(FN V(FN V(FN V(FN V(FN V(y,128),64),32),16),8),4)/2)=1))+1 AND INT (FN V(FN V(FN V(FN V(FN V(FN V(FN V(x,128),64),32),16),8),4),2) OR INT FN V(FN V(FN V(FN V(FN V(FN V(FN V(y,128),64),32),16),8),4),2)=1)

510 REM RAD(number)
520 DEF FN R(n)=n/180*PI

530 REM RNDM(number)
540 DEF FN I(n)=INT (RND*(n+1))

550 REM RIGHT$(string,number)
560 DEF FN R$(s$,l)=s$(LEN s$+1-l TO LEN s$)

570 REM STRING$(number,string):recursive
580 DEF FN S$(i,i$)=i$+VAL$ """""+FN s$(i-1,i$)"( TO 2+(12 AND i<>1))

590 REM TIME()
600 DEF FN Z()=FN M(65536*PEEK 23674+256*PEEK 23673+PEEK 23672,65536*PEEK 23674+256*PEEK 23673+PEEK 23672)

610 REM TIME$(number)
620 DEF FN T$(n)=STR$ INT (n/1800000)+STR$ INT (FN V(n,1800000)/180000)+":"+STR$ INT (FN V(FN V(n,1800000),180000)/30000)+STR$ INT (FN V(FN V(FN V(n,1800000),180000),30000)/3000)+":"+STR$ INT (FN V(FN V(FN V(FN V(n,1800000),180000),30000),3000)/500)+STR$ INT (FN V(FN V(FN V(FN V(FN V(n,1800000),180000),30000),3000),500)/50)

630 REM UPPER$(string1)
640 DEF FN U$(u$)=CHR$ ((CODE u$)-(32 AND CODE u$>96 AND CODE u$<124))

650 REM XOR(posint8,posint8): depends on FN v()
660 DEF FN X(x,y)=(128 AND INT (x/128)<>INT (y/128))+(64 AND INT (FN V(x,128)/64)<>INT (FN V(x,128)/64))+(32 AND INT (FN V(FN V(x,128),64)/32)<>INT (FN V(FN V(y,128),64)/32))+(16 AND INT (FN V(FN V(FN V(x,128),64),32)/16)<>INT (FN V(FN V(FN V(y,128),64),32)/16))+(8 AND INT (FN V(FN V(FN V(FN V(x,128),64),32),16)/8)<>INT (FN V(FN V(FN V(FN V(y,128),64),32),16)/8))+(4 AND INT (FN V(FN V(FN V(FN V(FN V(x,128),64),32),16),8)/4)<>INT (FN V(FN V(FN V(FN V(FN V(y,128),64),32),16),8)/4))+(2 AND INT (FN V(FN V(FN V(FN V(FN V(FN V(x,128),64),32),16),8),4)/2)<>INT (FN V(FN V(FN V(FN V(FN V(FN V(y,128),64),32),16),8),4)/2))+1 AND INT FN V(FN V(FN V(FN V(FN V(FN V(FN V(x,128),64),32),16),8),4),2)<>INT FN V(FN V(FN V(FN V(FN V(FN V(FN V(y,128),64),32),16),8),4),2)