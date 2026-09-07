# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Rayk Kretzschmar
#
# The MIT grant covers the code in this file -- the market/SELL layer and the scheduler.
# It does NOT cover the base85 `_TRACE` field plan below. That is no longer the reference
# dataset's shared meta line: it is one team's action stream from a public competition
# replay, and the provenance block above the blob records which. See NOTICE, and the
# "Provenance and licensing" section of README.md.
"""Kaggriculture submission -- a harvested ladder route on closer_cleo's machinery.

closer_cleo tier 9 with two changes: `_front_run` repaired (the original left it
unreachable), and the field plan replaced. The tape this file shipped with was
the reference dataset's shared meta line; it is now the 719-action route a real
ladder opponent played, taken from the public replay named in the provenance
block below. The clone detection, the terminal handling and the market layer are
the reference agent's, untouched.

The route is why this file wins. Scored against the opponents our submissions
actually faced (`tools/run_panel.py`), the field-plan swap is worth **+50,707
[+45,509, +55,904]** of paired margin at a 95.7% win rate, confirmed on two
rating bands the route was not selected on. The market layer on top of it is
worth +68 -- see "The route backbone" in README.md before assuming it earns its
place. Its two premises were checked against the new field plan rather than
assumed: `_front_run` reads `_TRACE` to predict a clone's glut, and it gates on
clone confidence, so it only fires when the opponent is running our plan -- over
six panel games it was called 4,302 times, opened its gate 0 times and appended
0 orders. `_terminal_action` still takes over at step 717, which is deliberate:
it liquidates from the observation, where the route's own rows 717-718 assume
the farm its episode had.

The `_front_run` repair is worth +656 paired margin [+496, +815] over 200
both-seat seeds, but that was measured against `closer_cleo` itself, which is
not an opponent this ladder runs.

Original header follows; its FIELD PLAN section describes the tape this file no
longer carries.

Closer Cleo -- tier 9 of the Kaggriculture reference ladder.

Meta field plan, sells reordered in place so buys stay funded.

STRATEGY
Same meta field plan, but the SELL layer only reorders within the market slots the plan already used for selling. Nothing is moved into a slot that was holding a purchase.

WHAT THIS TIER TEACHES
The subtlest lesson in the dataset, and the most expensive one to learn the hard way. Sells fund the buys that follow them in the same queue; hoist the sells out of their original slots and a BUY_PRODUCT WHEAT later in the turn fails on a near-zero balance, animals go unfed, and the farm quietly loses far more than the reordering gained.

FIELD PLAN -- READ THIS BEFORE REUSING
This agent does not use an original field plan. It executes the shared public
meta line: `scripts/cross_team_identity.py` over 530 downloaded replays finds
identical 712-turn farmer/hand sequences played by large groups of unrelated
teams -- one group of 29, another of 15, another of 8, with 104 distinct teams
appearing in at least one shared plan. No single team is credited because the
line demonstrably belongs to none of them.

What is the author's own, and what separates tiers 6-9 from each other, is the
market layer: which product takes the earliest slot in the order queue, when to
hold, and when to liquidate. Their head-to-head ordering differs from their
standalone bank ordering, which is the whole point.

Measured end-of-season bank: about 148,546 coins against the built-in
`starter` baseline over a 720-turn season.

This file is self-contained. Rename it to `main.py` and it is a valid
competition submission; or import it and call `agent(obs)` directly.

Part of the Kaggriculture Reference Agents dataset:
https://www.kaggle.com/datasets/raykkretzschmar/kaggriculture-reference-agents
"""

import base64
import copy
import json
import zlib

# --- route provenance ---
# Field plan below is the action stream team Kaggriculture Agent played from seat 1 of Kaggle episode
# 105940728, downloaded with `kaggle competitions replay` under rules 2.11 (episode
# replays are public and downloadable) and 2.6.a (public data equally available
# to all participants). Episode seed 1468242428; recorded banks Mohammad Yaser Hussain 92988 / Kaggriculture Agent 133474.
# Behavioural provenance only: this is a record of legal public play, not the
# other team's source code.
# --- end route provenance ---
_TRACE = json.loads(zlib.decompress(base64.b85decode(
    'c-rM%U2hyoa{MoPo(IhbDbjCTX>M0I?NXqq8=M!!Vga9Fz&Jmw{bt;Mx3uKUbazHZL}vHwuI(ogBeJKuDyu3pGBWbV|9<taKmYRgzy0#+pMHGx@$S>7S5K=~|Mv5L{L6oS`QXcsfB*THfB)NmefjyvSKoa8>rWpa?%#cW`}k`0>hRtE?#sWs?bFjgR>Oz<aR2c5UH+6$`wt(^f4;qWT0KAc(|-T%{Q33d<L~z$?tgf-T5rC7{@weB{VVr}uMfHV;r;h_U%&P3{o&PW6F&a*-G2Y^>wipM<*@(sIDC^YGxYxLpFe**K56~+NiV;2e(}La(_d#(vDV*y{)W?oUxvOO58(XMH=o~sc=ywng?;?|bwZ344deLu;qHgW(;AEhG<o`PV5g_8<hZ|l!P~t%Nh^2Qhr7r9!({cwUxXJAzQNnOID7q(g@t{7{0dI!WcCMRe*R&hL6KEHoAb;34Hxe?&C&iZw~ps;`qS6rVKgam1{WR8{w^E|VS!GoNhfadcNZI9zCfe-d;YD3M)5KO$cDfmCiAtFK~F9-v{Hjz|MGv&Pn#}Ywor0opC=#eW3(`F8T105&I9nk@Dq9T+!>3%J^7srOkMbC?$o{f(s2EMotD<To#*EC*nHXspQvw~KU>e^slC+mCvdV(|JRwU@!ygeS?c+N$y#>Y$q($Y(c4HIXX)%}8`)1yJ36Z8(=;D*@bD9-37q-*5PG?h2G2g-QRq~A{!j9}coh+6>-^m4@J*k4|KY>_?c+~>+CMzL|M32wr#=e&f9j{8zbKt%M=xXWfXPCf?DEt7=jl3}uG;YD@V*Uk-^(M#rGNabY_u~*v;!_Jnh#@<PUpjUxWqT{hPTlU%E>az(TIHX`C2<)1~V?WcMta;$2Y)fm(Dp!2k*Va!MyM}AGgsTXmEe*saw`j`2RGxj!&`d(<Ud-PC<L{I2^-!R~C9FJp<y<#N*lzQ9Zw98k&alU3mx~60SH(zzd^K)bUZAU=l}KV~mp=##4;p)TDyggyB-sXGZsCVYtL*!D7uaS~NcSJT;qau=3@BM>z1Oq95|z-NRqhh~tEwRtPMWk3YnjMMFJ}a1mQQf5XTto`k-7modz*XST?5-l?PJH2-iN;q|b?8JdXYP17!XBpm|)$0^!d{_3L#GALFfGL!5DA1Mp<r0o-b!7!eSx*uDbpX|69ivTG88Sc0-OWzH%o@=`?=%?vd&)+aTPsF>3!C~2Pa`>=^mx%Fn`w~H;2WbtR=-F11N~0?=9z)KZ&W_&n1z0Yklx7E(0Va}6bMItDRyUkW<JcCK0U}c7XSDpe7(<iEoBQZ|?uxF=*8L*pN<)WcYdSRc+MQPn#WSt9U#o9IwjS^4B;NOT0CazCzW^m6;*$Yi$Nvg@k&d$rlON>!<k{qSX3L_I;hj1YH}%=Bsy^G`<1bV2aQ`^iSudY|dVIJ$e6xRe`0LB?eq%T(!aqx}BRW8q8^e2V<-G#CvMndmLJP-h-0|oHg4bOy=;>Bm##uhKem<iP_D1Y^Nrmt@PU_J60Y0+nOv*#s;9qp`1C;)B{Ky{Gg|27`Ah19MUB>!>Vy<U`r;OzieKk2+GMxZ6=~ysywC(YABE7<JSr8Ymf9<lz=Vf`cwx@dKB<meaiGz=T+mPQwl{9{PXgL5XX+qJX+AZxl&0-c^X)kK7XHXiSBoLMSL`@s2_<lu3P$QdDaVp}5=WdFeS@uAL@@U$NjCL{BGWZHH<Cieb;Yg1D#^4cEPYnge>Z!va$YrBAZQ!|1zEiFtrTc>mySPV~XPlCNn?4HK6fG!>`cZPdz>KowtFuVn7&8+nu2>xYl$BQm8@)A~FxzS)q$}2-?*Uis^cBVVB;3H1;XQY(0aY4%dGdt4nsdS`|7epSPV3ozlkZZMDb)b}i=bQhwV790Hv03~LB_uo;|H!|K6rf|#mcbwmGXDUSHgD&m0#gY5y{v7*61=NQ4x4J_j2gp7(UnG{{D+GtzUbLboA~iiX;Yfjv-D%C{wdpy!Y~dUoNwEs-pP(WE#ye$2ZcMBE>rUoen$Q3p)YlB#s8W#L3u~9CAviCqXhA3P=voOLaxospc;yPmd!Tp8atOk%Nh*)q}aG6)Dg>W7$glBn~uXwUv$-W`rXyz$9@6i>i}KncR6_vQ{Qy3TMm+JI!&o>1v<6n0)x~C33p5j)v4+(HcxdR`Cu42LuAt(HaL_eka0gBW-0GmrEYw%+gw`YMyZwODKMfj?QjUT=JB*T}w>>jRjGVmn??FPGr1WSSc1rGNN~+-p)?7fEZizW6b;gWzXIkC4>om$C-A<w5l%^JQ_ES=*V##cx}L3+Kae!?qK9cZ*b`j%O>oW35LnhjXWN!_E^<Y8=S3!3~|@#a6~X)|C2d1V<4ZB<M%T;$lx1Jr~m2yPCtOycsBnfeqC}CoPP2Ag9-wci`R$#A9m}qKTNWsI`TFlq4~kB3aVHfM){AvXI`g8X7dLIq-xsd4Sw4`o><lWfYvADh#btW&pZ`1OHDt7?kFWRtI{APt%+~t?&0jL4BHw+KWH{d4BQn!7ze+5N;2=xhNv)^S?k7fSs~ayFM~H%#wxHkk2qSvneDLHNCB*G{J=t4MBg(7_9b~rx0e^Q4hM#DH5l0ry;9X(wAn^RiV!f|&L1r!MgfAPNUh5KpNmRJ#UB8uF{7H{@}#ce4~|h-Nxmx-x$OJ|z>+jImK3Cc52<J_0sqHK<NNm?{`{+?Es9FO$)3adEAUW$+nm<+`S;fwBA+CZU^G^CC3Tsa2={vcAO#>EjUyUh^43Vt13-SFZM%_qSenRbMEJm#z*o#4h&yd|q9D3g-neJ$lh}0_AwI_%xCj}gZn~f0=o#f{-0%paHPErLw`YuvzyZykPm{c;sq*FIpq&{tE@HX>onSYdh@$r8gxt1(3ymU`xV!e1ES;~X;Yi5<r!Ip<ZK2h^N#<2QD?y5cG|$6wDg?lvVxvHJxyXge<pk~?%QJHDoyJ^NRd|+{1_z~wGQ*ufEn;b1sl5d}@d=wPnv^C4Q#xIuKMJ=*Ss=9}gG&7bm7btvfO&ORyIP{0Kmey5M~l_$0<EHLoK#8aL>Kg+FD+1XeMyS3pI+qwJ7*a8isl2vkAurBiiB7MxPu~flCX?fmy%^19u}WP>Tn!k^x<t{?yh#_sFWQUq=iPD2IWpBFj}4AbOfm=fLVu5ts-NZfJcYXbSZ(Oyv#I{1U{<0a(G;Y+DJE(4~qk(7gZDAn-PU8cCVGVGlR*doGVx`YKmzVXqmu<emAqS%fLS18_!2WvbvbGMG}^snX9uJNo6Kzbu(=TWNL1B<$&iY1Yg6j3Char60T{uOhNe;3zpbCO7|A9r;Meri2d)$Dke0=&g|GUDaK(VO?N=N?AW!{Fo+&h0xc}lO;-|M(0X@_*P^a2#+WxLL0hX)mm>XgWkwEbx>A0AS{Mn~VLcPBl0w8Ele*Xi`V!dx*U&sJwlKOheYo@kKl_0Zi5QmBC~p=~SaaKvIsv>-ObplWl|hSl#7M;J#Gt<71VRkK92NhG#wkh<$D2@3^4$`BlWH2NSc()z0DfU6@`i?m{~wP9-DP)X$J?u?f<LSLAI=$}(R5MA;Yb8|ZjF4chRX*AelI3)g>v<oYjPTrJLBNAV?$$(os87t#8I)2_*R9nqwhjPO<F<Z<Amx8gICY{6^~kJC#$paybVkV1H%T1KmMK|I*X@0Uup63M(G*qRUKOT;!)E+*TX+yWicKc>8xjm%9pX6(Od8WCfuW36~av6g3_L3SvXRHY-Wd1I<aur=*@XOb1gkqBXxFIM!$PgohXP|`G*n-NbvjchjA})+|uPp8h#k7q-Jl(nvqKXEV4-(;(LgDL-APj2aXzq!gge$Ada0Pil9d&7&*xm+EQDxlLqNVE8NLw((%6#)vHnWz;+h)zN5I2TI@-?P{(4OHrw7_WB(W78BlYuh=3cX+&yokxA!@tLFwVnR7TX!2FizSan<;G-4R*aEQ|xC-t(19cvu3@%EhF{2dQ0g>sMwtR7&W!c_h-Nyv(Z4sE7p}AR+`ZZ<uUo5M*mf3{vDl^-(3;E?LJ;YK&H?lxofk4h!<2Ia+1g*6}@bL?Eh3p`#hxhJrp!L)K_Jv#3d_NqM>TLPt@?!ln5!utj)10DsAa=C-{7_O6bcJc_*P`vQVlDIxZH<e}{EobzbpoO!3c=+w4%3SN{Q6@;xQgT%g%tUU5Xc_glA76`q0t`=GKUNagq%Wx$ElJ@~{BTXwWz(@hs6V01hFbj1G7j#D(ESfnX7Xj)mV@y<}(uqM7?b%~<Ffojl+Jd9^2AV=ThOBGsIxXUvP8`_Wgpwnu9I5wP5|kqb0*+%4nImV!XKBfN8ID`Y$q=y!09#1`egruo8hl+SK}lx~=`mRi3%$T+wUUm*bz2H~1tq8YlR2X-OF`WJ4vZR0_u<Oz2*d#imkhPuJ(VaPEW-gD%)LQ)^YID{`{poeqcJ26#S}$d#4ighSIS&$6|8^~i7La0cE<kou?|TKWY9q5MfFDtGPk@C>U>*Fw%jI3J@e7D!cN=dWM-J(%Gz7R9UGKk(Urp4kjjiP^evu7tQ_5GY#BdcyEQ@54u-)QJTe+6&g>m-8(kxG^7?SM<$~3SX{OWjx9dHvfU_L0C|1x=iZLAjS4|Vc(PvGC?cqw$!A`DrB6JxZLRD%9Td2$)q5a0FD?OZ8XR018okmpXY-K&`TN;nH8BIBTW(N7vVNkIdYflfJQWNs(2}iB3Gfnd(1ZIf}T&cwTC=hyslkm5{b9`uqf-{=QR)@(rrA~=R>f+CD90smjs$!CABrj5Shw5ONB&{7k&TBi1prV->=gPgy?iHFy=82u$#VdB1B0kXRJFqTXM8ON!Z7<M@mdt#QQ6!;^wxb<Ip#q&o*!!KYx{<Y)C1Uxk)MKA3YKpmxfY@G=x~>GN_R+?@a1^BO>wtw0VqJASFIx4*2nr5Stf8l}4XF&gGDfDs<<n`I!UZMgq;B?{f_ioMq2j@MnRa33qP=mpO(Aj0vNp4<jDXJY7Gvev@|+{4g{+;xa3C~DQ;y5q7}Uxkn}pDwjZTduU^6Qol@^i-yDS!G(nFJlqw$B%{P7Le3_p$F_ZVnpGJ(H;QW7}45X&-2-)_0Qtqiseq;E{;-uO~y1I>3DH&CiyR)MX><FDOT0VW=R0x{@9VhYT7R<=n2=2<5tf3a-^DJX>?%=?ZNl~YOod082vD9Fk>(QHPXgw<r?IXz8HP3Q;lbVj+}YsoFk>&hni-D@L1!<uRh21F+R;2MozZH7l*geM9%%yOQFE*&-mwDW1*2?FE63(CSWKMThq8OC$0S!DqLGl4lQS~1uD3g%XjXJDOmfn?o+hNrp?PzkseXy;oV(`}dB2)MO6$Sczjj59&Gp7suFL7y~BPMN*<^r<YWGP4$F&Gtf$t1V)BDBQ4g|I#qC$vt2~?V=-`kCQFY(vop<0t8^H>08vDR_pZ`@q0S4UN_J}uWws;zF?@)7^h%RZT@B@eEp#pPGuE|uh$n3#UWa7RY(Xkc{Jnl%L4X|v70w}k#-iZuO^Q7x~JU-XKgEhPNv1xQZO$?4OCOZTw(YI6*djabV3}MsliYNvB~zCn8VhENoo<Xp9TQuIJTDYD{rbVx@m^X!}qR9xLdDamJH!nAe4PXF^^6!kIlq3&=mCDQ#Gh5Z3i?`DX_eZmuc6yVKId%0Q2tsw}NI|fl`<f^cfN>nYHEPsmUTZAyw|9bOI9GdM)G<WpE?+=SEJ%m{}t%qJg<^s5CYPWywO4QzsXjnO?21S`E`x0O-iBCuTrq!C~iT`Sx0cJBxANJhkF4u+6+oPNyWz54$Kifr1$X@|JlGH*G+Vm{qm@8}7g1hoG}quaiBAUMTgH)kwos*+LaPO!>JWzMtQ4g=+ac!^Mb;xtwa2U$7j7=c#=2)Fs#Z2^f(W;m2FQ8Z+-Cz%UTMDrR1%fhr1eb8!%axQH;^B;<kuG?IV_7sfq?Dt$MFiGZVBr!PkX6j;+r8ylPL2w#_~d_j?>kL43x_~|)c<y$jibt=N27o4_KsJw~uD=xd&yEUmQ(8gi{^zenZDC2eZ1bX6z6SuZi7%=!@7|Qti1DQH}>bt9&I9B!IR1??S;#QNvLT;~&b`dw^wyJ!AkqVlwSAfUCb3v=H1dWrT6!qX@+9ht5K?8>)A3xifaE4bj*fs>ylNg5AFs9Ioe32HM#H4Sm8HRxyQS#QT!m&}CaCp*-?O+^#%&M&_B5KYK+;Skd8mxu!drpG0J?r68l2IouzUmk%ZzANAlnlDh-r0mC>!j)|IF4adbxq~Bh0q(5o@Fgu*fwAh>tuMX=`~#jQUO*GodGUziHuhPtZXKyH`xgwhmzZboCM53Yf31org6UKtMFIu$git+wb{_q)bXD_tsxS#uR$Gu7(F=FXeL%=Oe#$}<^QqkIdnSbbda=IC!(%|%81r)Yb!a&w-W_l{IM}+2185)$(A@qZFsX%qwe`L{I2o5{W|%OLM%RT!m;r}hKRjLmL}sOb}%24{Vcq9>Z$ZvJB&!FM1G4UtC+r<OG|ZHDoQa&z-Fguv5MZC<A!qB0u~WW5r6>&WNZu#skc(LDo{vPUR!C#w<~EsQxkLI#kOdTn~Y-AhD`Ew3HchKaWb46e0(T7uSivt-BDHx#pA+~I)sxszADh=OmhSnnIOse8Dny6A9B<vBk@F7X%;W1L4fCE3nFEaSG<tLc6y|$lr%77yC0y=0<>WLX$(2U6s{G2fw}cKuIJlo{N)9b9&LO~gJ^K}I(;o1!05HFm%)ExIV;{p2?0f~2Ul?dYWSNm3hzhh3?va`=eA~5rBF};{O5_+q~3NSZNG?g;U5^f=v1a4q$>qCY#E7IZlb6xh0cLdY=>PZp{qF(Tc@XxgLjxPPNZo>#U2vHq-84`i3l5AV18p6pE!=<Dl}Cqsa~<s`?a3SU}$Ou8BvunmUaek1}b$-mYy2A3H_AR*nw3gV@`x_$znl>KzGtmXqukV*_+F5Tg<%{JkvF`9Vfp9ywD686D-m!@--SN)8r98ymwFjUZC->U7k?Tb|}Cimj2)vpUkxpcuudEew-~#Xv&H(f`XdnR)+_rY}I0FWlT46IWeI7s$k`u$U?cJRoRlBJ#(E@a4yo)0FIg$S`5rS@nfQ&PBu57S(3FR>*%NWMGanh%xB(B$$z2vRCY0W>aesGL`NtVm9RjKIpZP;fl=&Y4<sXfWGK1<((HlSMLIUrIglv5(1XY1PmaP`pJ?I>e?;}t+-`)BXG>?LE&-zTI{7a>BQ!=Pd?k5{|7#(f!1Hi%97a_!dmVP5ob^=|!r8Tg0$wY_{vc?R#N<a^bL36yB_ejieu<T;y5sCcU=gyW<7_5BYyi>9Hz&#k)wHMVsWDUMWhU!9XNs`a+f8r`xQsj!WWGkUW+5A5<Z1DmgAQs`Ex%;GnT})E3J`@xZ5&Ro?%@F30B}PI7T8PUtdx6??wu+Xg}K5CBQvRSK#|U1*;ERjCUHH9{czmew02wBC#iB^H9M$0sKD;RdtXH5E%p{jRG)H*Zl!}^QOy2dKNU|yRy2k!1l*Y^fZ43l;*Fv?8ljX0W|m4)4o`)Xm81|9-%Xx?JBwNY$v${U5Y+%?Lz=2|t5I2tQ=W5hTFN!aG%<c+JTM|*+cHT6ZQS5++$yW2T1K8qX(<k$j9URCFXtyj8^BC#iVW}tR6QjAQ;{2)P)}Ckb+7TSLh)eIkkg}R{jrgfh|mi4(d!CSl0RW~<4zX~33!Te)n{y9qP0qKa?+lPzjaIIKc27heHdXRcre`o=AMbTA*G`L#wt5HM8nTRf8T%hw3kTOCohGq<}`VNYnsvyu?SP0MZU)_g3Q;|6oxDMtd!tD+)8k{nL$oVS)(8t!dL|*rC!SAqVc*@Zbb>m)AMMyfRGB$d1ph~!h<i!BI4TQWa4>qpYoHQ52Yj2rK}{IK^9Z3>dl}^8Q-*vSXQ&AwuGU?$&dbo2%t{J3@5adZ<z<<wWw+<QPJCyDz}mLNd>M5Q^K`sAhXl`&|n?4q$BdPf}sM`bVavg+2_sanMP}r(o6xYFG<ylEn!u%7bjm-=;$EQ2z&E1WQNCUKWoec?ss%p#*uUZcGFTViE;UHUe;%07=^n9@jZ~e?$lLND$ul8AlAJz8Ke)zr~`ySHO=NYi&Pq+y!h@2E?f$gk><@=8C;zsCup=~Q^J$lC{wW>g(*d)o<fi8SB1j`L9{R?m#~-KS~?d|km+c08jSO*pc=w_QghIuG_K}DaU{p7o^jf^mBdiUZsJnCoO#XM!d~4EOUgz^AdOLdoAry6?afx%Mw#>PwZf<{!?z&?gs6kB`+QkbM}Vf{tpIFl?Qzg7MUjjAFliugZpJH-$`oP9EbahI0MEciPH`xmtj4)gr;O8L6KhW-X;}Q~$No&N013~LM#B<v-EimAec`p^DYcDxX%|<BgJ@wWD;h(2b)P;6>cmB%2`T%mQ#*Q2Uj!tbZ+3c?9H@AHLs>=bO+4GYB#Uzz2W+h4Myv>R(TY463ttzm8&IWBU-j2l(2?%-Qz=bY)sv>1?KsN?Cngv)Us3X<wlJ)vW27{pDv3RxW9ikJ@>EZcb1n<m5XD3xB`I?Ae@Iz{w^=gla2A0xu>Xt+SnKWVnjGfT4p2M<|9Ir-L+%Q@bs@J;h4Y4#*SN()YmB9oRLa%KLIai>)>@~hwA%|wX%!IBh=!5eVJsAc(~5vX-v~U*Gy&n^KABcV`)cO|4Ql^JVDCGvOdZy#?Jl=fp0V$QvD(BcE~-+=CDB5?xn}ECB$~RtK%MTUX3W4kT}PFAkDaP|V7??X?FKLlsSD3!ocXf5EV;|d{Tfl1<?t$QyU`knB4xUwoLewOHBwZG(Ql%E;kFgIsZcO^9JV*IU~ZayA+zpqR($?Qt*f@vWFbVbg>oFt@v0$SKpB8Ym$(Wyq!xy$YRoj!{KC?p#`M0KVVY==@xE{uRV$=VbWbboAHmrRajtDi^ut9i+7&D7?b9r=k{MJKGSs<5j+cw)b*2q^bs=s?PfV7HU^_^+H^KrwK~&q>Sh-Se_4kQVP;v062sWQ+;pIiwxvjKe_b2Gq7csrk_NYDZ>M+9IS1PCOd(no-r$_Ih6(Dx0k&=uJsfR8VfyY9=$mnrB=7_uZnj;Y=Jvv^B1v(9h6WX?v+HDIgn5Fm&mG0^tYq$<iO*4jwK`IUvZL)AvaY|i6z%sIsR%b#+ficu`=7?-_={j%^Ca%0VgB?|wTYcLxfbX>ZG_=DUeVA8qs27Rk%JZ=J26e~AJ^K7e<U$9duj4Y@R*eCN#Z%fyjU8V&x8he*OmVI>$aRH%Bj!q*GWDb?hLGE-3h33*t^Qxe{Em&{F9B{aoN)q~u;wsrGi8)nQLe-Eu5|C+^_8y8kgSAQog=aurq~BFfxLob30>5xl!rocet+&nCZz%UR?(>15-Z)LS$gAPZk~HHU(N$0!p<p9G&iJ@m5F(fKQrHUXP|7rQ3Fx_;0LTy;l$a^%&5GkY47y1jz*iRl9+)I8z^b_9cXHSph~U~W2%Oou!2!ptwEZ|>+$;>5ibPe5))~uvC?6%nnu$Y9NJE+Hj`-#10DpK@tU84qI~-WEGmDqhiIWCpR^W0W)Q7XME8qv*Rorku$*kk+hq6d%EuE)5yNI{(%W?soSvW=wKjP_Xi+LwAW$ku6U|8d*5|PhMdlGR(TXLG9Z{<40S=rguK9GgHM7VuY_NATg8;VU3g{;6I-sU%(=J%OBtu7PU9xhz4EJ+;<-Z3T32g33Y9(f)T2Z2P+^vj+FlBld`xrx;efcQxQP_TD_*-*2Nv;GsCSL!VlyTDJ@hJ21g`YgUn_5rNUIVZ|N#TXA>%bvr2vFe8Pl|4mNJ0ZfjJq*YY{YGhCYzYB-Mr2l!a~x=&E(@RLw&e^e3{fsa6kqJ0K!j<_ACi#BfYt-aJ=-EIY1M8HeHuG2r!vRLf9zrPwG8g=#W{N3u((hg&(^ErCLt@<xfPDbYD$T*;9WhnDTU?i6*2&Wx8}gP7)mSO4UtaJ^SfF201f22HKtkpQlGaSDy;qi+C-1;Y>70GOwC3Ct(G@Tr}NI49EAh+H-W932^zEy`R|xFP$OT^Jx%VUZ&Yu$(I@cN?xu*n;S3MY6U`bb5=R40a`F9H>wI^FBHTJ<d1TzSm{=QK$7|4SJpkpNS<cnWl<YCv)9P!nKA5c5!yQ(I;|n3&kG)g4$K^LJ%peWLS;0@_9ihM$3gXa<^sU`;1%Hlghtna-NrhwbpR3(A@Gg5oUE(9*tAIoQ*WLsnkRYv<VrS$Kgi~A?fqL(mEyHagH2NL3z}|~lLqm}OG&YZ{WARMmih<kxXhKt7gPy>g7taf48Tyf7uQIwh)S4^dM{gSvnjN7XWC*k2_CmcuB)<Hq|a@U+r~PQfH9l3Kt@?Hz2J&?0Rw(JU1=<Z6@?env{DN?&{>zzvRE0H8#AR-h1QkZjDz~*w6!c3M|YX_jIyw(xz~CcNsE`dty!wKWd2mzh~Cx2EzrR}O?<CR!iv8On4}BKywTaQcfdJnGTAFEpXbW(bD}(f3zpauE^%UR>uNzav1pD*vR{atZmag@WqPSqdLPXUNf`aM+$GDTUnZ2wXgWL=X6#qNskf?=3Yre3x-Of=<cZ?WsCK0iIW;+6Pj<V(Uf^IR@YE;Q;sA14Z%hZC<-23n_4cVC&ua;ak=0;De4Sctzo(1xQ5Gwv@~xIwpWnI+-%ni*3ql7^Py*F-_XOXO>HB9G6C0t}$JsP#)lV*9R@n3P@P9ti0U@Mm=)O~AiRm9)rymlcg|8H`B9%TlBC<x!Kv#L+&}R3XwQS&0Dig8_AgGYW_%7I~a!uLoKqwWkW(Y=!O%@%jR9^(5#}bp-5y=;cQt*By$yiYOR_kZO{eGFya%DXl^q|Jdc(vguN3)aIjcCSUmJu0FIzmPXkji?)@x}2*ynga^Gw^QrB~!CAq8t%rvbjy&jJVNDn<OK34{UKjd(GAUWBVLlxl?NwPs}FJ!p+77se~of+h29s>d<@wDcry{4#Oa4oraE%cBsF381F+y4e8!Tc}=4-|8-o2tA0bK1IxzJCbbNBs!6vdtx0GhGrGT^?;@%;^RiXiMP+459ztgufK5Tz3xYnB9o5X)5=v<ZjBPHCN=cwuXQqG5`qr4q2P-qLf?|$}%LxWsksgS=)t*x@-EHv<d<Dimr!_FdESv0MTO_t5tuB8qkuix#Axlfs&~aYN1d3F-qWAPqXIJNCOThE6Af<y9dvdYbao1T9y<N*1p%;f}dvO4VbqXppuemPt{DnYGNB@<L{kT=~En^mPHe1X(6+z(Y4zib(fiPab2yjma-Z!7$e|Y!P+xwRW*sN>t@-tJ^Lo1-`6{<GP`+4N0Sd7m)Sky=@qryM#^h$ys_W*!>GAUG3t06{t<KXzF&@7G;S7k!6Uiq_jnncj6Tx>%(?91yIyq@SIyV-?LjPeD2)20|S2DrS{I2LT;nCZ3xgm8nRe)TYj`qgyDOj3$j9e=giZmrmXnkckaTYg<vS_xy5;CVud73hP!1@a5_i^!AnqTo7gWIEjfbv4^+I?(Fosq1|oD3^dBho_`yAz0z-%2JPci3k%<Fps8}SKb=SY%s5MIqqq^Oh43<J)@*jrHzj=eCgPlTD*4aK-jc145lK{?vZUwt}q))lQ@x9Lq6}rK~f$Z9zZ8!{D*5aeqLNyQhz;t?{jmTmbB{WPve8zgo;V(|Ml<MiPmW_JG(hcMM7i!n~%QZ`>t!%a1=}9LYipz7dlSSbOpuXnAfd52stcKd@XK>{IJzDWH~gUhNWr+MG-b(ZFITB^wLs|QsQ`;*9Xseh?Qlm7B(<>-xrGf@xr>J9Hq)0MxYm0x{Dgm9bmvMFrbmiteN&)QSRTUq!*0(7V~SQ=06*n5kZq4dy%M7$t}vxkNB+FTXi)ofkh(Hn~WU!v=p?<6{!VvpR7f(g&D>CPlKHt3Gh8mzvG-AG39R~6+EKxJdi`Nfhud=@%*-MfTx+@__8@ds|NHKoTQ3^JJ+(K<7&PRf3ed;I%;1cNmw}3=^>ZAPG;dy!l+!)w*$xLuFpXt8x&|YTi1nNgNz7%leP9tdw%X-=Z`9|F3RGa$<nLPn_6{=ihnE^yuAhXF#h!M{`<Sf`{}3O??2rCF#T}<?YH6go{Nu0pS|!aN1u&&<>~)yUK^;mmu`y;!3fI4PaGBO1!sAbZTU^-|LGr3{{z<&RPz'
)).decode("utf-8"))

_SELLABLE = ("STRAWBERRY", "MELON", "MILK", "WOOL", "EGG", "TOMATO", "CARROT", "WHEAT", "FERTILIZER")

_FRONT_RUN_HORIZON = 1
_FRONT_RUN_ITEMS = ("MELON", "STRAWBERRY", "MILK", "WOOL")
_BASE_PRICE = {"MELON": 250, "STRAWBERRY": 120, "MILK": 160, "WOOL": 200}
_GLUT_WEIGHT = {"MELON": 3.5, "STRAWBERRY": 2.0, "MILK": 2.0, "WOOL": 3.2}
_LAST_STEP = -1
_CLONE_CONFIDENCE = 0


def _public_signature(farm):
    """Compact public fingerprint for detecting a mirrored build."""
    counts = {item: 0 for item in (
        "COW", "SHEEP", "GOOSE", "WHEAT", "CARROT", "TOMATO",
        "STRAWBERRY", "MELON", "PASTURE", "COOP", "WEED",
    )}
    for row in farm.get("tiles", []) or []:
        for tile in row or []:
            if not isinstance(tile, dict):
                continue
            for key in ("animal", "crop", "kind"):
                value = tile.get(key)
                if value in counts:
                    counts[value] += 1
                    break
    positions = [farm.get("farmer", [0, 0]), *(farm.get("hands", []) or [])]
    return (
        len(farm.get("hands", []) or []),
        tuple(sorted(farm.get("unlocked_quadrants", []) or [])),
        tuple(sorted(tuple(position) for position in positions)),
        tuple(counts[item] for item in sorted(counts)),
    )


def _signature_distance(left, right):
    distance = abs(left[0] - right[0])
    distance += 3 * abs(len(left[1]) - len(right[1]))
    distance += sum(abs(a - b) for a, b in zip(left[3], right[3]))
    if left[2] != right[2]:
        distance += 2
    return distance


def _update_clone_profile(obs, step):
    global _CLONE_CONFIDENCE
    if step not in (4, 24) and not (step >= 48 and step % 24 == 0):
        return
    farms = obs.get("farms", []) or []
    if len(farms) < 2:
        return
    player = int(obs.get("player", 0) or 0)
    distance = _signature_distance(
        _public_signature(farms[player]),
        _public_signature(farms[1 - player]),
    )
    if distance <= 1:
        _CLONE_CONFIDENCE = min(8, _CLONE_CONFIDENCE + 1)
    elif distance <= 4:
        _CLONE_CONFIDENCE = max(0, _CLONE_CONFIDENCE - 1)
    else:
        _CLONE_CONFIDENCE = max(0, _CLONE_CONFIDENCE - 3)


def _front_run(action, obs, step):
    """Sell one premium line immediately before a clone's expected glut.

    Modified from the reference tier-9 agent: the original returned early when
    the market queue was full, which in practice was every opportunity it had.
    See the comment below. Worth +656 coins of paired margin [+496, +815] over
    200 both-seat seeds against the unmodified agent (62.7% win rate).
    """
    if _CLONE_CONFIDENCE < 2 or _FRONT_RUN_HORIZON <= 0:
        return
    orders = list(action.get("market", []) or [])
    already = {}
    for order in orders:
        if isinstance(order, list) and len(order) >= 3 and order[0] == "SELL":
            already[order[1]] = already.get(order[1], 0) + max(0, int(order[2] or 0))
    planned = {}
    end = min(len(_TRACE), step + _FRONT_RUN_HORIZON + 1)
    for future_step in range(step + 1, end):
        distance = future_step - step
        for order in _TRACE[future_step].get("market", []) or []:
            if not (
                isinstance(order, list) and len(order) >= 3
                and order[0] == "SELL" and order[1] in _FRONT_RUN_ITEMS
            ):
                continue
            item = order[1]
            quantity = max(0, int(order[2] or 0))
            if item not in planned:
                planned[item] = [distance, quantity]
            else:
                planned[item][1] += quantity
    shed = (obs.get("private") or {}).get("shed") or {}
    prices = ((obs.get("market") or {}).get("prices") or {})
    choices = []
    for item, (distance, quantity) in planned.items():
        available = max(0, int(shed.get(item, 0) or 0) - already.get(item, 0))
        quantity = min(available, quantity)
        if quantity <= 0:
            continue
        price = float(prices.get(item, _BASE_PRICE[item]) or 0)
        priority = (
            price * quantity * _GLUT_WEIGHT[item]
            + (_FRONT_RUN_HORIZON + 1 - distance) * _BASE_PRICE[item]
        )
        choices.append((priority, item, quantity, price * quantity))
    if not choices:
        return
    _, item, quantity, gross = max(choices)
    if len(orders) < 10:
        orders.append(["SELL", item, quantity])
        action["market"] = orders[:10]
        return
    # Every real front-run opportunity lands on a turn whose queue is already at
    # the ten-slot cap, so returning here disables the function outright:
    # measured over a mirror episode it fired 0 times in 717 calls, with all 11
    # turns that had stock available sitting at exactly ten orders.
    #
    # Displace the least valuable SELL instead -- never a BUY. That is the tier-9
    # lesson and it still binds: sells fund the buys that follow them in the same
    # queue, and hoisting a sell over a later BUY_PRODUCT WHEAT leaves animals
    # unfed for far more than the reordering gains.
    worst = None
    for i, order in enumerate(orders):
        if isinstance(order, list) and len(order) >= 3 and order[0] == "SELL":
            value = float(prices.get(order[1], 1) or 1) * max(0, int(order[2] or 0))
            if worst is None or value < worst[0]:
                worst = (value, i)
    if worst is not None and worst[0] < gross:
        orders[worst[1]] = ["SELL", item, quantity]
        action["market"] = orders[:10]


def _terminal_liquidation(action, obs, step):
    """Replay-derived safety net: leave no sellable shed inventory at season end."""
    if step < 680:
        return
    shed = (obs.get("private") or {}).get("shed") or {}
    market = action.setdefault("market", [])
    already = {
        order[1]
        for order in market
        if isinstance(order, list) and len(order) >= 2 and order[0] == "SELL"
    }
    for item in _SELLABLE:
        qty = int(shed.get(item, 0) or 0)
        if qty > 0 and item not in already and len(market) < 10:
            market.append(["SELL", item, qty])


def _shed_access(size):
    half = size // 2
    return [(half - 1, half - 1), (half, half - 1), (half - 1, half), (half, half)]


def _move_toward(pos, target, tiles):
    x, y = pos
    tx, ty = target
    choices = []
    if tx < x:
        choices.append(("WEST", (x - 1, y)))
    if tx > x:
        choices.append(("EAST", (x + 1, y)))
    if ty < y:
        choices.append(("NORTH", (x, y - 1)))
    if ty > y:
        choices.append(("SOUTH", (x, y + 1)))
    size = len(tiles)
    for op, (nx, ny) in choices:
        if 0 <= nx < size and 0 <= ny < size and tiles[ny][nx] != "LOCKED":
            return [op]
    return ["PASS"]


def _terminal_action(obs):
    """Observation-driven final-eight-turn harvest/drop/sell controller."""
    player = int(obs.get("player", 0) or 0)
    farm = (obs.get("farms") or [])[player]
    private = obs.get("private") or {}
    tiles = farm.get("tiles") or []
    size = len(tiles)
    positions = [farm.get("farmer", [0, 0]), *(farm.get("hands") or [])]
    inventories = list(private.get("inventories") or [])
    inventories.extend({} for _ in range(len(positions) - len(inventories)))
    sheds = set(_shed_access(size))

    available = {
        (x, y)
        for y, row in enumerate(tiles)
        for x, tile in enumerate(row)
        if isinstance(tile, dict) and int(tile.get("yield_units", 0) or 0) > 0
    }
    actions = []
    pending = {}
    for pos_raw, inventory in zip(positions, inventories):
        pos = tuple(pos_raw)
        inventory = inventory or {}
        load = sum(max(0, int(v or 0)) for v in inventory.values())
        x, y = pos
        tile = tiles[y][x] if 0 <= y < size and 0 <= x < size else None
        if load > 0 and pos in sheds:
            action = ["DROP"]
            for item, count in inventory.items():
                if item in _SELLABLE:
                    pending[item] = pending.get(item, 0) + max(0, int(count or 0))
        elif isinstance(tile, dict) and int(tile.get("yield_units", 0) or 0) > 0:
            action = ["HARVEST"]
            available.discard(pos)
        elif load > 0:
            target = min(sheds, key=lambda q: abs(q[0] - x) + abs(q[1] - y))
            action = _move_toward(pos, target, tiles)
        elif available:
            target = min(available, key=lambda q: (abs(q[0] - x) + abs(q[1] - y), q[1], q[0]))
            available.discard(target)
            action = _move_toward(pos, target, tiles)
        elif isinstance(tile, dict) and tile.get("fertilizer_available", False):
            action = ["COLLECT_FERTILIZER"]
        else:
            action = ["PASS"]
        actions.append(action)

    shed = dict(private.get("shed") or {})
    for item, count in pending.items():
        shed[item] = int(shed.get(item, 0) or 0) + count
    prices = ((obs.get("market") or {}).get("prices") or {})
    sells = [
        (int(shed.get(item, 0) or 0) * int(prices.get(item, 1) or 1), item, int(shed.get(item, 0) or 0))
        for item in _SELLABLE
    ]
    sells = [row for row in sells if row[2] > 0]
    sells.sort(reverse=True)
    market = [["SELL", item, qty] for _, item, qty in sells[:10]]
    if int(obs.get("hour", 0) or 0) <= 1:
        already = int(farm.get("hires_today", 0) or 0)
        for _ in range(min(10 - len(market), max(0, 8 - already))):
            market.append(["HIRE"])
    return {"farmer": actions[0], "hands": actions[1:], "market": market[:10]}


def _base_agent(obs, config=None):
    global _LAST_STEP, _CLONE_CONFIDENCE
    step = min(int(obs.get("step", 0) or 0), len(_TRACE) - 1)
    if step == 0 or step <= _LAST_STEP:
        _CLONE_CONFIDENCE = 0
    _LAST_STEP = step
    _update_clone_profile(obs, step)
    if step >= 717:
        return _terminal_action(obs)
    action = copy.deepcopy(_TRACE[step])
    _front_run(action, obs, step)
    _terminal_liquidation(action, obs, step)
    return action


# ===========================================================================
# Market-controller overlay
# ===========================================================================
import math as _math

# Per-step remaining sell volume of this field plan, measured over c27 self-play.
_SUPPLY = json.loads(zlib.decompress(base64.b85decode(
    'c%1Fr%Wm5+5Cza*39{~j!?(Ii3pWj#)PQRsXp4SH(SNTlZOK$D%hrRG91k$}ECK|GWl5pP5&z!5eqB9m??2xC_S${8>%g|40o8~KRn)i|T_c-Ng)B~CGN496wl}hgs1QXm@KJ@zO8JSLEoMTcp!~L+F{jWC^e|LF)=(2sf$PIb3(SlNzsDBEF#JfoWe(t$Yj9w9c;Cbw<7UNFSXW_+8eK!jXnZ0v6}ZhU25LvUVmLTB{V)npQt&Tu2T?{8u6>1DeP;Bfh-txjrG(rgadmg#C&QQ5mb7*zObT%PjIEHq#)0xwmcrH0IS6;r%ds_7fjeO<R-XVDHtFe5b{U9c@TIh4Qa~f2^712`IfKEUA#@B*lD={N5Gf8RziqLrKOgSyKR;|X>+lpP>YsCQadB~Rad9Oo3_rH(mxt||haX&ATwGjSTv-akk00C3!|SKjX7dw65Q*tshG7_nVVGkyprl}RZvx~bgg>YpF-fdKOSG4qgU%8bqxwVs6t+gzh!`qtez1P$MN(W?6824OUyMG5Y$A?9(^>?+g>mRks6oAK>ZeGxbZYtsodn6F-$d?$<E};~EL)F^?O7_S=&9^w^}PO$2eRE-I>Ru`&4T`{s6B{cFwQ{YZl6U*zQ14uWyS3#%h2Z*@^*MPQP3v8n8;y4cWAPRbdmZHJgFv)oG)UwHJsJsBlnMRadB~RadBm-FjM*T{4I2j>|PvW80OtT4e<Ic^F9%mLxt<aObni{eUSnSOm>`25B5IDhw)1T#~HJ2gbkb)it^`?XCZfm;OhyiIuT((rx*gdOtM5Af}2MpCW=~4u!#b8dq^Fe(W!z<VQjEXR6G?ub;2p#H~XpMB5DU|K3=`9*UzC3<m5IO40GEoV6^e>(Kih?vsxDB>cI}F?O-s7>4zgO*m=mOMPEO7fFHFt)1`zxoKzFEYZV<Sf2W`*g3~vl6)Si2btbe1*(mA?61N3mCrB|}<jgtQPJ>6GFRRV=>G|o`Y7^F*FlVr6C;{`%5t~lbSY!)lcb=RE!hfF_mzI-r-D(o354i67ZQuEZwrOsCA(S1oU{8hVL>-fNRvtUO?m%zt9OxwICh{0%a-kZ?nHV;0J{oL}oHQfG!C2wLe($Yu`<RKME{uGWj?HT?+Td1C5YbH5F*r?^*4GKtKIO3v+vWF6XxHyrn;6*2-<p>3c(Rs!pD~m+;RUgj8S*-S*aeT2QB@B!|NaA0p<>w'
)).decode("utf-8"))

_I0 = 10000
_PRICE_FLOOR = 1
_MP = {
    "WHEAT": (25, 400, "sqrt", 0.80, "log", 0.20),
    "CARROT": (35, 450, "log", 0.20, "sqrt", 0.70),
    "TOMATO": (60, 200, "linear", 0.40, "sqrt", 0.60),
    "STRAWBERRY": (120, 100, "sqrt", 0.70, "linear", 1.60),
    "MELON": (250, 300, "log", 0.20, "sq", 3.60),
    "EGG": (50, 332, "linear", 0.40, "log", 0.20),
    "MILK": (160, 122, "sqrt", 0.60, "linear", 1.60),
    "WOOL": (200, 105, "log", 0.20, "sq", 3.20),
    "FERTILIZER": (100, 200, "linear", 0.40, "linear", 0.40),
}
_SHOP_DEMAND = {
    "BAKERY": ("EGG", "WHEAT"),
    "PIZZA_SHOP": ("MILK", "TOMATO", "WHEAT"),
    "BRUNCH_SPOT": ("EGG", "WHEAT", "STRAWBERRY"),
    "YARN_STORE": ("WOOL",),
    "ICE_CREAM_SHOP": ("STRAWBERRY", "MILK", "WHEAT"),
    "PET_CAFE": ("CARROT",),
    "SMOOTHIE_SHOP": ("STRAWBERRY", "MILK"),
    "FARMERS_MARKET": ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY"),
}
_CENTER_ITEMS = tuple(k for k in _MP if k != "FERTILIZER")

# Products the controller owns, mapped to a reservation price expressed as a
# fraction of base price. Everything else keeps the tape's schedule untouched.
_RESERVE = {}
# Sort SELL orders by gross value so the most valuable sale takes the earliest
# slot; market slots resolve index by index across both players.
_SORT_SELLS = True
# Ranking key for slot placement: "gross", "unit" or "impact".
_SORT_KEY = 'impact'
# True places promoted sells ahead of buys/hires; False keeps the tape's layout.
_SELLS_FIRST = False
# Only these products may be promoted into early slots. Empty means all.
_PROMOTE = ('MILK', 'WOOL', 'STRAWBERRY', 'MELON', 'EGG', 'TOMATO', 'CARROT', 'FERTILIZER')
# Extra slot priority for a product whose remaining supply outruns the town's
# remaining appetite. Such a product is a race, not a hold: its price will only
# fall, so the units sold before the opponent's are the only ones worth much.
# Ranking purely by current price gets this backwards — a already-crashed product
# looks unimportant precisely when beating the opponent to the floor matters most.
_RACE_WEIGHT = 0.0
# Products that may be promoted only from this step onward. Selling wheat early
# lowers the price an opponent pays for feed, which can rescue a cash-starved
# rival; deferring wheat promotion keeps that pressure on during the early game
# when starvation actually bites.
_PROMOTE_AFTER = {}
# Products promoted only while the opponent's public money is at least this much.
# A rival near insolvency is the one most helped by our extra supply, so we hold
# that pressure on until they are clearly solvent.
_PROMOTE_IF_OPP_MONEY = {'WHEAT': 200.0}
# Force selling once the shed reaches this load, protecting end-of-day drops.
_SHED_PRESSURE = 80
# Reservation decays linearly to zero across this window, spreading liquidation.
_RAMP_START = 576
_RAMP_END = 716

_SUPPLY_DRIVER = {
    "MILK": ("animal", "COW"),
    "WOOL": ("animal", "SHEEP"),
    "EGG": ("animal", "GOOSE"),
    "FERTILIZER": ("animal", None),
    "STRAWBERRY": ("crop", "STRAWBERRY"),
    "MELON": ("crop", "MELON"),
    "WHEAT": ("crop", "WHEAT"),
    "CARROT": ("crop", "CARROT"),
    "TOMATO": ("crop", "TOMATO"),
}


def _mshape(func, x):
    if func == "linear":
        return x
    if func == "sq":
        return x * x
    if func == "sqrt":
        return _math.sqrt(x)
    if func == "log10":
        return _math.log10(1.0 + x)
    return _math.log(1.0 + x)


def _mprice(item, inventory):
    """Exact port of the engine's market_price."""
    base, throughput, below_f, below_t, above_f, above_t = _MP[item]
    if inventory < _I0:
        amp = below_t * base / _mshape(below_f, throughput)
        value = base + amp * _mshape(below_f, _I0 - inventory)
    else:
        amp = above_t * base / _mshape(above_f, throughput)
        value = base - amp * _mshape(above_f, inventory - _I0)
    return max(_PRICE_FLOOR, int(round(value)))


def _remaining_drain(item, step, shops):
    """Units of `item` the town consumes between `step` and the season end.

    Shops fire on steps divisible by 4, the town center on steps divisible by 12
    with multipliers that step up on days 10 and 20. Still-locked shops are
    credited from the day they are expected to unlock (one new shop every three
    days), so late-game demand is not understated.
    """
    if item == "FERTILIZER":
        return 0.0  # neither the shops nor the town center consume fertilizer
    unlocked = set(shops or ())
    live = 0
    pending = []
    for name, products in _SHOP_DEMAND.items():
        if item not in products:
            continue
        weight = 2 if len(products) == 1 else 1
        if name in unlocked:
            live += weight
        else:
            pending.append(weight)
    n_locked = len(_SHOP_DEMAND) - len(unlocked)
    pending_total = sum(pending)
    is_center = item in _CENTER_ITEMS
    total = 0.0
    for s in range(step, 720):
        day = s // 24
        if s % 4 == 0:
            total += live
            if pending_total and n_locked > 0:
                expected = min(n_locked, max(0, day // 3 + 1 - len(unlocked)))
                total += pending_total * (expected / n_locked)
        if is_center and s % 12 == 0:
            total += 4 if day >= 20 else (2 if day >= 10 else 1)
    return total


def _count_driver(farm, kind, name):
    total = 0
    for row in farm.get("tiles") or []:
        for tile in row or []:
            if not isinstance(tile, dict):
                continue
            if kind == "animal":
                animal = tile.get("animal")
                if animal and (name is None or animal == name):
                    total += 1
            elif tile.get("kind") == "PLANT" and tile.get("crop") == name:
                total += 1
    return total


def _opponent_scale(obs, item):
    """Opponent's expected remaining supply of `item`, relative to ours."""
    driver = _SUPPLY_DRIVER.get(item)
    if driver is None:
        return 1.0
    farms = obs.get("farms") or []
    if len(farms) < 2:
        return 1.0
    me = int(obs.get("player", 0) or 0)
    kind, name = driver
    mine = _count_driver(farms[me], kind, name)
    theirs = _count_driver(farms[1 - me], kind, name)
    if mine <= 0:
        return 1.0 if theirs > 0 else 0.0
    return max(0.0, min(2.0, theirs / float(mine)))


def _reserve_price(item, step, obs, shops):
    """Reservation price for one unit of `item`.

    A fixed fraction of base price, decayed linearly to zero over the
    liquidation ramp, and scaled down when the town's remaining appetite cannot
    absorb the supply still to come: a structurally oversupplied product is a
    race to sell, not something to hold.
    """
    base = _MP[item][0]
    frac = _RESERVE[item]
    if step >= _RAMP_START:
        span = float(max(1, _RAMP_END - _RAMP_START))
        frac *= max(0.0, (_RAMP_END - step) / span)
    drain = _remaining_drain(item, step, shops)
    supply = float(_SUPPLY.get(item, [0] * 721)[min(step, 720)])
    ahead = supply * (1.0 + _opponent_scale(obs, item))
    if ahead > 0.0:
        frac *= min(1.0, drain / ahead)
    return base * frac


def _plan_sells(obs, step, slots, short_of_cash):
    """Choose SELL orders for the controlled products."""
    if slots <= 0:
        return []
    shed = (obs.get("private") or {}).get("shed") or {}
    inventory = ((obs.get("market") or {}).get("inventory") or {})
    shops = (obs.get("town") or {}).get("unlocked_shops") or []
    load = sum(max(0, int(v or 0)) for v in shed.values())
    forced = load >= _SHED_PRESSURE or short_of_cash > 0

    candidates = []
    for item in _RESERVE:
        held = int(shed.get(item, 0) or 0)
        if held <= 0:
            continue
        inv = int(inventory.get(item, _I0) or _I0)
        if forced:
            units = held
        else:
            reserve = _reserve_price(item, step, obs, shops)
            units = 0
            while units < held and _mprice(item, inv + units) >= reserve:
                units += 1
        if units > 0:
            candidates.append((_mprice(item, inv) * units, item, units))
    candidates.sort(reverse=True)
    return [["SELL", item, units] for _, item, units in candidates[:slots]]


def _cash_needed(orders, obs):
    """Coins this turn's buy orders require."""
    seeds = {"WHEAT": 10, "CARROT": 20, "TOMATO": 50, "STRAWBERRY": 100, "MELON": 80}
    animals = {"GOOSE": 300, "COW": 400, "SHEEP": 500}
    prices = ((obs.get("market") or {}).get("prices") or {})
    total = 0
    for order in orders:
        if not isinstance(order, list) or not order:
            continue
        op = order[0]
        if op == "BUY_SEED" and len(order) >= 3:
            total += seeds.get(order[1], 0) * int(order[2] or 0)
        elif op == "BUY_ANIMAL" and len(order) >= 3:
            total += animals.get(order[1], 0) * int(order[2] or 0)
        elif op == "BUY_PRODUCT" and len(order) >= 3:
            total += int(prices.get(order[1], 50) or 50) * int(order[2] or 0)
        elif op == "BUY_LAND":
            total += 4000
    return total


def _race_factor(item, step, obs):
    """1.0 when the town can absorb everything still coming, higher when not."""
    if _RACE_WEIGHT <= 0.0:
        return 1.0
    shops = (obs.get("town") or {}).get("unlocked_shops") or []
    drain = _remaining_drain(item, step, shops)
    supply = float(_SUPPLY.get(item, [0] * 721)[min(step, 720)])
    ahead = supply * (1.0 + _opponent_scale(obs, item))
    if ahead <= 0.0:
        return 1.0
    glut = max(0.0, 1.0 - drain / ahead)
    return 1.0 + _RACE_WEIGHT * glut


def _sell_priority(order, obs, step=0):
    """Rank a SELL order for slot placement; higher goes into an earlier slot.

    Market slots resolve index by index across both players, so an order in an
    earlier slot is priced before the opponent's matching order in a later slot.
    ``gross`` ranks by revenue at stake. ``impact`` ranks by how much revenue is
    actually lost by going second, which is the quantity times this order's own
    price impact — that promotes steep premium curves (wool, melon, milk) over
    large but nearly flat staple sales (wheat, egg).
    """
    if not (isinstance(order, list) and len(order) >= 3 and order[0] == "SELL"):
        return -1.0
    item = order[1]
    try:
        qty = int(order[2] or 0)
    except (TypeError, ValueError):
        return -1.0
    if qty <= 0 or item not in _MP:
        return -1.0
    inventory = ((obs.get("market") or {}).get("inventory") or {})
    inv = int(inventory.get(item, _I0) or _I0)
    unit = _mprice(item, inv)
    held = int(((obs.get("private") or {}).get("shed") or {}).get(item, 0) or 0)
    qty = min(qty, held) if held > 0 else qty
    race = _race_factor(item, step, obs)
    if _SORT_KEY == "unit":
        return float(unit) * race
    if _SORT_KEY == "impact":
        return float(qty) * float(unit - _mprice(item, inv + qty)) * race
    return float(unit) * float(qty) * race


def _hire_run_cost(hires_already_today, count):
    """Cost of the next `count` hires. The engine prices the n-th hire of a day at
    fib(n) with fib starting 1, 1, 2, 3, 5 -- so a morning's first hands are nearly
    free and promoting them past a seed order costs almost nothing."""
    total = 0
    a, b = 1, 1
    for _ in range(max(0, int(hires_already_today))):
        a, b = b, a + b
    for _ in range(max(0, int(count))):
        total += a
        a, b = b, a + b
    return total


def _cash_raised(orders, obs):
    """Coins this turn's sell orders bring in, priced off the shared curve.

    Deliberately optimistic: it quotes every unit at the current inventory rather than
    sliding the price down as the sale proceeds, so it over-states proceeds slightly.
    That is the safe direction here -- over-stating the purse makes the labour guard
    *less* likely to fire, and firing when the queue was solvent is the failure mode
    that costs games.
    """
    total = 0.0
    inventory = ((obs.get("market") or {}).get("inventory") or {})
    for order in orders:
        if not (isinstance(order, list) and len(order) >= 3 and order[0] == "SELL"):
            continue
        item = order[1]
        if item not in _MP:
            continue
        total += _mprice(item, int(inventory.get(item, _I0) or _I0)) * int(order[2] or 0)
    return total


def _fund_labour(action, obs):
    """Keep the day's hires affordable when the queue's buys would eat the purse.

    The engine resolves a turn's market queue in order and silently drops any order
    the farm cannot pay for, and it clears every hand at end of day -- so all agents
    re-hire each morning. This route opens 29 of its days with BUY_SEED orders ahead
    of its HIREs. With cash to spare that ordering is free. Without it the seeds take
    the money, the hires fail, and a farm with no hands earns too little to buy the
    next morning's labour either: one in thirty in-band panel games spiralled that way
    to a bank of ~0.

    Sells keep the front of the queue. They fund everything behind them in the same
    queue, which is the tier-9 lesson and it still binds -- this only lifts HIRE past
    the discretionary buys, and only when the arithmetic says those buys would starve it.
    """
    try:
        if int(obs.get("step", 0) or 0) >= 717:
            return action          # terminal liquidation; labour no longer pays back
        orders = list(action.get("market") or [])
        sells, hires, rest = [], [], []
        for order in orders:
            op = order[0] if isinstance(order, list) and order else None
            (sells if op == "SELL" else hires if op == "HIRE" else rest).append(order)
        if not hires or not rest:
            return action
        farms = obs.get("farms") or []
        player = int(obs.get("player", 0) or 0)
        farm = farms[player] if player < len(farms) else {}
        head = []
        for order in orders:
            if isinstance(order, list) and order and order[0] == "HIRE":
                break
            head.append(order)
        # A SELL ahead of the hires funds them, so it has to be credited or the guard
        # fires on queues that were never in trouble -- 29 of this route's mornings open
        # with a sell, and treating those as starvation perturbed healthy games and cost
        # two of them outright.
        purse = (float(farm.get("money", 0) or 0)
                 + _cash_raised(head, obs)
                 - _cash_needed(head, obs))
        if purse >= _hire_run_cost(farm.get("hires_today", 0), 1):
            return action          # the first hire is funded: leave the route's order alone
        action["market"] = (sells + hires + rest)[:10]
    except Exception:
        pass
    return action


def _market_agent(obs, config=None):
    action = _base_agent(obs, config)
    try:
        step = int(obs.get("step", 0) or 0)
        if step >= 717:
            return action  # proven terminal controller; leave untouched
        orders = list(action.get("market") or [])
        keep = [
            order for order in orders
            if not (
                isinstance(order, list) and len(order) >= 2
                and order[0] == "SELL" and order[1] in _RESERVE
            )
        ]
        player = int(obs.get("player", 0) or 0)
        money = float(((obs.get("farms") or [{}])[player]).get("money", 0) or 0)
        short = max(0.0, _cash_needed(keep, obs) - money)
        sells = _plan_sells(obs, step, 10 - len(keep), short)
        if not _SORT_SELLS:
            action["market"] = (sells + keep)[:10]
            return action

        def is_sell(o):
            return isinstance(o, list) and o and o[0] == "SELL"

        opp_money = None
        if _PROMOTE_IF_OPP_MONEY:
            farms = obs.get("farms") or []
            if len(farms) > 1:
                opp_money = float(farms[1 - player].get("money", 0) or 0)

        def promotable(o):
            if not is_sell(o):
                return False
            item = o[1]
            if item in _PROMOTE_IF_OPP_MONEY:
                if opp_money is None:
                    return False
                return opp_money >= _PROMOTE_IF_OPP_MONEY[item]
            if item in _PROMOTE_AFTER:
                return step >= _PROMOTE_AFTER[item]
            return not _PROMOTE or item in _PROMOTE

        # Only promotable sells compete for the earliest slots. WHEAT and
        # FERTILIZER are the only products an opponent can BUY_PRODUCT, so
        # promoting those ahead of their buys would lower the price they pay for
        # feed; those sells are deliberately left in their tape position, where
        # the opponent's buys have already drained inventory and lifted the price.
        merged = [o for o in sells if promotable(o)] + [o for o in keep if promotable(o)]
        merged.sort(key=lambda o: -_sell_priority(o, obs, step))
        rest = [o for o in sells if not promotable(o)] + [o for o in keep if not promotable(o)]
        if _SELLS_FIRST:
            action["market"] = (merged + rest)[:10]
        else:
            # Keep the tape's slot layout: sorted sells refill the slots that
            # already held promotable sells; every other order stays put.
            out = []
            queue = list(merged)
            for order in keep:
                out.append(queue.pop(0) if (promotable(order) and queue) else order)
            out.extend(queue)
            action["market"] = out[:10]
        return action
    except Exception:
        return action


# kaggle_environments loads a file agent as `[v for v in env.values() if callable(v)][-1]`
# -- the LAST callable defined, not the one named `agent`. So this stays at the bottom of
# the file, and anything defined after it silently becomes the submission. A guard in
# tests/test_entrypoint.py asserts that; do not move this without reading it.
def agent(obs, config=None):
    """c27 with its SELL layer partially replaced by the market controller."""
    return _fund_labour(_market_agent(obs, config), obs)
