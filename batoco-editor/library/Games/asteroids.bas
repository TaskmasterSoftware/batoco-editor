#!dfile:
#!dfile:        Asteroids
#!dfile:
#!dfile:     Keys are 8 and 5
#!dfile:
#!dfile: type run and enter to start
#Asteroids from https://github.com/tomwhite/zx81-not-only-30-programs/blob/main/src/asteroids.bas
#!machine:ZX80
#!error: Not suitable for ZX80
#!end-machine:

#!machine:ZX81,LAMBDA1,LAMBDA2
100 LET A$="\!:"
#!end-machine:

#!machine:SPECTRUM,NEXT,PLUS3,TIMEX
100 LET A$="O"
#!end-machine:
# (graphics A)
105 LET N=0
110 LET A=0
115 LET B=0
120 LET C=0
125 LET D=0
130 LET T=1
135 LET X=12
160 LET R=INT (RND*27)
170 PRINT AT 21,R;A$
#!machine:ZX81,LAMBDA1,LAMBDA2
180 SCROLL
190 SCROLL
#!end-machine:
200 LET N=N+T
205 IF N=100 THEN LET A$="\.'\. "
# (graphics T4)
210 IF N=104 THEN LET T=2
215 LET E=D
220 LET D=C
230 LET C=B
240 LET B=A
250 LET A=R
255 PRINT AT 9,X-2;"      "
# (6 spaces)
260 PRINT AT 11,X;"\'.\.'"
# (graphics YT)
270 IF X>=E-2 AND X<=E+T THEN GOTO 500
275 let B$ = INKEY$
#!machine:ZX81,LAMBDA1,LAMBDA2
280 IF B$="5" THEN LET X=X-T
290 IF B$="8" THEN LET X=X+T
#!end-machine:
#!machine:SPECTRUM,NEXT,PLUS3,TIMEX
280 IF B$="o" or  B$="O" THEN LET X=X-T
290 IF B$="p" or  B$="P"  THEN LET X=X+T
#!end-machine:
300 GOTO 160
500 PRINT AT 11,X-1;"CRASH"
510 PRINT AT 0,0;"SCORE=";N