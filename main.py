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

# One route serves both seats. A seat-0 recording was baked alongside this one and
# measured on band 56063196: identical banks in all 87 games, with the resolver verified
# firing 719/719 turns on a seat-0 game, so the split bought nothing. Its source episode
# also finished 169771/0 -- the opponent had died -- which is the free-win contamination
# harvest_episodes.py drops on purpose. Re-add a per-seat route only with a panel that
# separates it from this one.
# --- route provenance ---
# Field plan below is the action stream team Sufi Afifi played from seat 0 of Kaggle episode
# 107046935, downloaded with `kaggle competitions replay` under rules 2.11 (episode
# replays are public and downloadable) and 2.6.a (public data equally available
# to all participants). Episode seed 296865885; recorded banks Sufi Afifi 77652 / Mohammad Yaser Hussain 49259.
# Behavioural provenance only: this is a record of legal public play, not the
# other team's source code.
# --- end route provenance ---
_TRACE = json.loads(zlib.decompress(base64.b85decode(
    'c-rk<O>Z1oa{Mnk_krvtDatpF)H@@rW;oD?8|wiv7+}{hV5|>g-wgkEQ(|{jS7l^GWL8ny#qLQhvRU=MUuI-v<S+mG;@^M!{jY!d{l&lh^5W;a4<BAUY+n4wZ~yh@|9<?z<Hx`L_WOVS<$oSO|MKFyPk;LL=lAz-KE3|<V)Nqg!~X8^-^<;@=9d>A_V3=!f0ljy;r}-0@BHch{l_2jm)cLh{`{LC-oD?za6f#0%-v6Kf4uwrg4g$l7n^PP@rNJw`=3AmV%F*p_n)S%ejL2FumAYz=i{S3Kj=7`V;9dqO}~BK=h>TvFFrM8^2)Qvv3Gs<>Fv8WzdnBD<EPJEcV6~1sFRn?o+3N=?(X&8=wF!s*`MO~9QGeRe);hFPIT$`O?T9W2hYbn?u8Hg{hP<%|G0m5{}Wgu^YP*>c<l2}ABU$UKbg&rYSQJrNvDAYO9{N~)U?Ch$Nl^Hr!T`qhW!tpTQYgW_{ZauPlIi(RjZ3n>tXWVVMg<@9=|gkq4K21)n*NB{L<6-b!K?-Aanf3-^KkjdGF~Q4*fnp;Ou>;BN7b!>2x`7L0C}Ud&79g>5juZf4>^$U16Bne8=IQeS3{@2lLFv{ps7~7tc+F=Nb5|ek~bqz0ufJ7&{0C7F;0DIG|)gj}1_-Eez=RY-d2hm9%I;=dUU~m^^Owp=AqA2RXAawVea5KQN8@hM6}M{-|+dkIg#%&Ui|^e}}(4{>pjC{kwPj*B^iV!~Xrpx9{Hm+x&<do&>*GF?fL;pFHzq8O(kR_ubKHIs5A4e$O12aJlU7<}*BArE^2o@z63WFdJRo)8y5l%g$MI+Kth<NY7EDgZX>HNcPT^@iEWSOt60!wRbpap4QgNtsPH?C1-WA?-s0c@~*pll{IdcMRT+AO&4eQpG~RX_M0n(NQJ{)LQe9&rFe>7WAW-`jyAivGGkHQ%j|vf(nmlLd!AeuWPoRG=i=c-2#IW;J(@>@pfsAmOkCDlYq=74e&J{?H5qARW#<vx3z~a+;1752|Fwr_kWn61LC5*BhI?rC0yoy4hckG{ab~5Byl{B~qjz!#<i=D!-{7XW!hwguJ5V6OG{(S>w#G7{XE4AI<*>2`0u=nXD2#a`0}$IO4H2?Ez7ir)Fim!4C_>sIEJ$K~szm})Yed}0Askph|EupRo@;Bp2f;+~g2_JgrU4uom76z?d2H}F7L!Y+cS)+b2;RBEqS0M9U1__A$~?tB;(NA?*2Zh^JaUD*HIK@gR{;y)ji1O+_m10O;LnB=+z{*9C8%%Kk|~&se1Ymq(0evS4O@oL&VLm<IG{ze%PgYhh9&ZwI{g>+_#8}vcY1;w_#0z*UBiN4R@nI5l)oaMZ_mwXa6urFysdHV1FOw=QOAtSxGH6{?s}0~=d3Ok;aLlEqIS?Tn^`UEYS_INiXkDgIL3MKre|Hv!f5NlB)QGn1D(M0<~T;l1_2;Q!>%e{F2k4uQ-oVpD;u=Y63N0Q9Rmej<1}LChGK~GG0Z59sdbMD00xj%0y?r;cl}Ie5=B|*QgROYxCfIJ0{B@Af|&%k1TQjh9w+$9p652aj=~puL14=GxCNt6-t*@D{m)g)1h@d#eK?B)q08dr-Pg-)V_RU(!@=~-jK8glCy#G@5O(Aivu|dM>1G5FoGz!w!7e3d&q}D_qUhc5$8m_3+o>7p$-3RhAR~BWvC%giMR6or2!G8p){NG%(|kE4+yCtT{_yer-Qm0a`}cnWYa2NS>V3;P1^@~XgDX(QBI0@0d(WJYEgo)@95b$;y<T*6H2t}ae?G?*GsW$Z`zkBs3MPIPoFymfo-cx)<-*YICTN+hQ2&fOF3g1iZir7dXm&||mT~x6acz-aS4x<(j2|Z@23ZR1dQa)hi4`+%!Z`0Raw7TDvlb55q`|x{ZL#6ODN?k7wg5U8YCG|KXQcMfrb$_kdox-HpzHB>s-L6zdVl};&y8V+p8)COAK(U@rAJ|dVD8_OM&*vrkbU}ic)U>=s^ec5J&$qdlddR}XLvvoIp|Q~yWZ0Ybq6sYU^oyy2%8eegaNi=q_l%pMmHU#*#dWbyY9s`f&>XFm2;oW#G_01x_}8ulMqYJ;5+|O9LGW$bZ7%Oo*beF%Y#nSK{me25*rF`hdDjpFjQjpseCcmcr;QWGfs7)3~W5zf$H!>b2>ZkOlM$Y@i~}J$ZbfQ+~TkLc+RF-IjL2RTGvPe0FE);^@7%(%+k(fU5a&<%oJnfkga%TOV(UAnhQ)_PM^p#2MAw1_;U$P2*e=i?6<8ulWDfAoI4tM{91E|H(l-`7U&1tm3_ostSWQLHZK$TlygH(oB{)Yo>Q<VmiqRggGmS5G`dsFcGBU0|K>tbM>1|DL^@)|XD7&>-?Fwpr@=dHu8#S^!2(f#!5lbhx5k;0uyxl1i^gT{5Hmlky-VGuKu^btKXF8fg$Rbl74Mz=wuxgV*obUQ#)#O=aT&d=lxl~XW6cq`Kg2Esd&9`!^zm=t5({qXsU7(^NmG*Eqv)kn3`$+%Rr}u=Bf6uW&TEtjmL`lBpzdu+U51<H^YeD*ycaVdn0tX*G;TpZ9(dWdAyEs`oK59@_cj|*kI`{J(EMcq;DYO#bF?eiQelc<Z^6$jcAo~;QT&pP_aZF?hKGS4@te5d7z4FH&w&azPcFV<PC?m`vQ|dHG+s5nw$Pgb2O`y?oRE=d2y8LuWa7WF%M1K+*dsYA+vH4eboac?U_j%Dm0B@aJ?PbA$nkie{`mIYACCbmO;X8e>`#xm+@?XP8{{w#s;IR<PK*P_5FbE~g92*mY>a=5<P)tJ2_@4hOIpFpF=94$X}(uGfH=B}<M!c<afZdoP-x9eU@=9o8)gKcN*r(3PmziKB#SK06;?S8zJyE!g41BAqSvim-%?1bPKEa=b+H%Vm=Hp#w5<fz!l%9`9o*l*W=@7Q<SA)rG3qup2@tB(D9vHQ&M?K@a2~+UxsG^@JWj2N0{Zz?U}n;s00dsGwd7+)0-jaO{~Lb&Gy|*A0Dv8Dk{UNudN^Ab+HR!$MYi9JUoI9(0y$|!JxZt8ZXcR_P#hdf??l!nzXeiP8X9SZcU$aI^a*h<7H5e+cj&Ii^90cuP1{WKM%ZixJ)9}|Gx1icw6nPJjJ9kUZ*?A}^i)2VnzVMR3NRm|ryY+K%@q=g3NX1=xmrpBxaCf@ffnE=?M+uOB7a5u%xMkqH?dhe*io|$_`E(=qParji9S!&!~!Y@0Ps$yOyVo9TA3`%3H{*KU`sHeB^TAIE;kl@1r&J^Z}%jplw%6d`X&Q~;N)sk=OM8*3Oi78Vk)oT1yrQZUx;9OHejU>i<hIiEy{vS3lKSKCL%S2Xxqyx7mNx%@7bMSA?wyxiN}tV$449-oh0JBrL}r1l(i~R*8*V{<}<mmaUvq9nYwwv&x~p^w1_6p_zY_0j}D7xxW$<*B<%(-%P0$m@^x#~d}$^hbH}v;ZG5xz!_`@*<OAD4{I(aB2fx3+|FD<Av|XVWMeSDV&|Wv><DtACDA@RQdIZiMAM|6qI=2A?i%JPxPvgEoaS5lqvit*nf5;R_l0n)}MOE>I?7R3t2f7rheI$P}iGu72*>rBf8UAcX1A-D>&EyLPz&TO{#a7`|ln7*q;!MY~aW{yVj`<H~e}FgE6+f4+v+7FYlau7G&|o@1=nv>afNHo&b3fJIyW+KW!C`;>;1_p2Z#3AVyyxCI&z(Ki_seaCT7jHe)M`q4W_j=P@#!t)YwM2i$XHKCi|mxmL67{VQ*UHnCrl<MqOM~Q$+`EG4*B|iE`cL$_()|sj-PR}Uz<P-*SMH9ov+iJs0=uG(!=Fdi<8AG@@Cnr3JOP_s)vw>xIlH{dvoKFY~_Q_^mAq+Jy?w3%}5jkXZd&l4o#jdI9l2YASkK_%>8(3>Z>-LKTh?jpW~^=LeDTq6Qs$};+0P$w*vDW_!=>om*ka3vDtvTWn;vPDQs3Ni95^maHmFPCeA*rFb_^yU8>&|eg|TqcV%G<s|K(0p_a@jfunH33v(^Oes(nksgR0<5Ih!T=mTF|7U&2cNp?d;RfLkDL6j!^go&zG#k@M4RB0B*81(tU2QFT%5w^=yDP%fSP8caM!)S^TVFir$nmi$AN<eE1+SpR1nW&Q!oCQ0UOYio{m7`u}JZGau?70`jR}63OWbNOO%F~-g#8JU+!hJyUb&SexD-`*QjFrOj0Z+=;kul{OE2*C*0Q@xMu|uH*^Ux{<T$kkz0Nh+r;b~cEA?G3mbGw(5VL|$p>3JS&boCK-1BOGA444znD}=?9PZGK3XLg^$vaQNHVNo}}Iap$wI_2el>WhnU+Lga&NFb}9)xik%I6h#J8q5P=U5x;-q#{<`KF3&H!`zWKGrpIvDUvU1Wn<T5@^xr3uT-~DQXx8Xsh=)?kVS>?ah+Cn?3BFh(Gsm<kn*?r9F*ke%mljVMo{VHybs2?yi7HLtp{3Xp>i7NLN*Iz6^u=}^d$IOU>UuvJ51M#_@S9O=!-N{uoN|7O5juxw^GXsY}sfZVnPR1wWth3WGg7fFo-hw-()vQ5`P)e3M&49my<xHikJi_PE(+X{vew^EVlS7pP&lYGjKO(+E(Pg9M-9KVJ|9aypodO%}p;C6FUrWNf6h<Ci>1(trL1i(Lk3G^zB@W*4brTfTmy8Eq+Z3N=c;>x8Ni{Pu4RxRfB=U&5Yz!m8#@;0AgP}L_o`06{^9Y*o!WsKo&ExR$p%*;OR+$DgE&^+HTj+RE{Rid08z_3?$(hiSkr(qNM@|uHE>K*v7nmdu>nHOOAzuOn;;yi!ReW{2h@8<r~ubAjTwXsIzvj#zyEc75Y9Sa`A3f^C7jyM~pY;`vOBlFg`7X(PQYaS^mb#pg{qMto>Kz0J%z&qcRP21`L0=W;Iemut+(`;>b<Al_e=4rk*%vB`1lf0s<Z;7z<l<&n_R9kVe3c(g(UP!%e|ww!D^0O(R=5`g;SJA+ESa6{uv8X~s0+POz8*jo_E0&tTaN^&UGW#Y9W=l~JcVGD+ULE{U}aRfwPO0va#KYA%=C=moZ^va`JgyW825nl?wyB^ESQ0y$ZorcC;ogrLAT3HR8+i`ntAlH##nmnr*9kD3y8!D3FR(m)GJV~QS4w_Hr&zBtnw>|?Ysmi5Vl6MSTZTgeuE{SyGF^r)1Uy^~%~!#lnZyjKHYVGwgk!L8j_idV{2436D2i*zf(BJle#Ul=-;FH?teq`_l?`_{^_f{T&$pX!wmfsm8`Od}dQd0#3O`UB%c#ei|e*&!Oc2XrAtkca^`nzp>FlsL(aR<J~a4<Y>kX|yt?NR*oa5F1J1QAMrII!mLnpOvP0j26c!Eadr+UhLX>6)b%OU>Fda*AR^>dL4s1sOVlyer%?dvHRZP2NkI5vktAhI}~@`+fb`Gq|C5n(K0SkLLKf}7zIs^G)G9}8=#mCAcR(nI27aBo~oQta*^Mm!)SSX!7OOGWM|klludW0OAwI85)&T-kRikM<zg#}1*Y@M)*kw5$@8KxrAYm8$v=L{hQ-CkId;SrUxjAJ&RPYJ3~Nj4Lm9`}IQv=Y#q`v~g+6@*L|S;ehi50>*8hmK_abrHUaI)Xm5RRZzyJPdh<;<{E@1>_oWjJ=w*&&Yt9uoKD6c~8>YiL+E=M;_ZVm!}UeMA~f}x^^u3{1AcQWZ=C#zePQR>u`GPtKSelA-<Do90VIqG0gpe`Ja3v430T5*)WP&J#V4z{mfC(qQH6b29F!`qHoDq}4_Ve>H{u%M;Lavn1QnRV<_#N^0zs-_lSrPM^huwX^tky#gC;Zwl#YGZOKPsak3lw6k7;Jd_YVW(!5-FyuIheZHJp2<xXEy+Pc6~W>pG3e*4r<F1G9aiA<(QF(Zk|v=qpC&@EIC*5-{x=g~{L<2kBC_chvN`0SV<$f)p8vjr%A2>}gAHZL|1=C0y1N-PAhp(d>4vsQ&2)I&dgJ0O5@keJ51>yw0oZ|TF1qv<&b%r^6VRLz=T8fcrzf#u0LTyx0pYl9c&=e^YubnYUEqE)YYNyQesHqpFv50C7y(Asxop}3lCfW(9eL;?@liVAuc#=USxk?zPuUg6++a8aqx0dw0;T)W$};u<6_F~|V7qZ)RZc0e1BHbK7HB~rYyhsALQx%}<yTD?U>XZdCKxn3I51UBeNimI&lR?dD=PkpUHcKG@Zx&Idy;BU!c|z(dBbO>T3H7ZEP*+{Y7VJe)UMLTLUds41?fRx6go5nTBssIA{!>|T(-_uuuu;&10LI?R#@86LTK8oJX(p@u6@*iWky`+r{KlqRlA0*I7%pr9rIiUee*N(`AT$wk`jr|h|UepvL4P?5Br;`8putFWCj{ufmB@Dj6)VKgK)9!MfohI!9<^6^#HhN=MlbRuWm{ym&~6>i~2@8ZzwU$JvukAmp2bySUztssd*}@K;#v91vz!z2=fAFY5F|ni2~ZbZPx{2Q1AeqwJu}hgdDQNnG|e3#k+k;HFCg$@=_H>M~d#*kr`j!<QZ5V9p;C?6jeEnXN6x(y)_0X#I%RNyU-~Q3C;cs2$dz&-vk23mCawduG|ccu-sM}NHna|p@A{=#kfn26#nbP2k$hFMKj<T$G(?VE?!Bmi>07CisU_KZf>o-Ea89PitB`({Qz1I3W}bklc<@6PjrFOHB$Vc@5|CNtqVQJ!fG0ejckN?EI>@f00#Yt$>jyM@^-ZvY^-9;+&9|*l15dBP1-O`IVa4UD2UTLPKC9k@WIHAJBofY6*pGmxx3JnTv$e2F;ihga<Ma(v_z~MaVQA@C%dwzh``FuQ>=<E6LOTU(dg7dz&B;)g~UjNr2^irLcyGInnfF<4i%oJh>36wZ<>5w3N}=v@(3Q4LLF4LK3d4C#Ik?)-IxFe!3ko8rW6$B!oVpGX9S?;_c=re4AnmjGO<uD;kHd0we44ci6b1#W04|lQUg|L=>Z(W<a)$kN)pWJPeznJG;f|jQXp!4QwSq&BH*P@0}NTYa5Ig;FJfngJf3XjrF0RidOQnPX5lhfA-zNqVe>`p3qst)KtlM`Z50!$p_;%XiCZ^G@b@A2(O0Je<0=vuo+}Vd{TWmA&7oCrstOMmra)9tYKr7B7Gt1PmCJW_SnQMAb;TlQoc2+ea9T}cvErjl>SpD$gi8mxD?}@;Nl~UjafVP8Ec!!PQca?rjB8DSbpSWWBaQR1np_sTCFPJNiTDh_ZwOwBeaMC4eW)4d=dCLQfm_B_KMP|GmT`Kux5^0`yVFRW5wNbCve8r-V0VP5F$DDDBhpaxL~jzb%|%Uh&M5#x%gncpB&kHX@FyU9TawMtsS=ne1kM$t62(v@PptSN8H#P__{GCQeN;@`$&y<m$vDO@P(qJHB`zWpX<HGcs)?HBTpU;_!iH8Z!u*soAJ2UZ9+zRKqMu<Gj~z*yylQKzp-%=uZ;?8t<UzzOmu#)ML-9=^99hc2pjSX(f(IvvGd75*%<&j7{#RN^gl9QLTh9;;v1Fs5K4Ht9j~PM%Qez^6NZ=1mm?NfIN<WHYYl{WYlF3Unww3X01`C-hv^dp><xPu=3OZkQHG!pp6P8acH8#>dH6=J0xkNgI;9jf6hnoU?U=!(=70hb_GlOg|C&!B=_GLCm%bX&4ah~|1*mW6s!75QK_n@2joH2FE)lj@@g1Cu9XxM~jATM6#>a+8%Qk0Sy7l}Ftl^Wa|#e~SlY6=h+P-p^J6qwc-96!ZgoZ60)?Xwr!5<(t4orW4=;d~PZe{);YR$-N=7}s<vYEX+fc@;sxwS^$HMFWUwMM$+;u0n~O^~qIiLjw^#quwOT5L_eykt0e#k(>L#vEY>pIouX9R3xb@ayTH3KWNDtWOt@4$|^6KLLY4mH#lI9cYpcp-aW0{2i?gVo=(DwG*Us%t@}fjjj}*|lxMKqrpSTRO-d!oH)^~SpEGsAubQGLhQ2DK6&sn}R3eB*j2p$D6a^UudL`u)P&)TgBo*4YiIkRz*>IXEbKiOPVU~*vj?qk+Iu~BtrPf==y>5E>th6~FUs0qq39hYT%L~em6fmPK_ro$WmK9pBy7SOIW|V;v;2`+Z#78@DZ4;Z`)W#NU7}QUkmVRfib_ETDmO`RrA;2K%I#p9xK09Ok(@Ta_6)2?T-&PW0vjs#{-F-JJ+o}eK!O{!JcrQ}l!N>&kuWp|8W^oXeY>V=IeTR`<a0TJebC_4x*GbSB)0cG24NzOmW8erD0u?~cNFlxR11jXzb7xb{9wG|YO@+#n7S;JicAz)<hLQvi0~rx5h9BoTu*5-6rAIg3LGEY7)JYonu8d=7aq7DMfte#yK%v({U_L7<a13UW&=JXD+pm{2!>fOA%?N|8&{F<*xu`^IJg?|2Lr=<{9~0dKkq@4WZwSJ3sa2|&2+5@t=c6g8R0CitN*>KLd(UyD(cik3M>mrl4mc}=ut?V4eH-;rkb%{YtB`GlqK|<A)G80}R@9!agzJ@*!@1dS-RLX`Zw2x-Y1H8ibZ`dFE?|-cof7rh_yaIla`ceH^sv_Quk$QuWswTEXvM-0Z0}+WI4Ja^JA4q&Qzwrv`@b!chB1!I&wOAMkif8WAWhi@1?^@=f8+~^_;8&|Nm8owI&hV9{!px7WbDwm$a~7b3^^e>u!I1=eq{?kpNy9zN!2e`mAesHAUC?CaL$zFz5miLeWki$B5w5;QV2=xsxywqaY~jd`BW=1kf!)4tCpmXm)rF6VL{F!P*PQv5xD_4Cdr`4qy*OyLP7E*nN=hhSjiEQiJp|SY^&-dGpqHvIWW~yE*9ltC-VVJl19u#1l%B>;&Ln<RFYq?Yv;OIA|fHBfIrYngBomv9ZQ~IR|eS?+LUT6nfWHBh7I~f?V{?@t{E~>N;oE_8=$k6qyBVU7u+S%g6xRE;vq!r;v$h44%<}C^D4ha2#2<l=boh>zz{dn{K%t-oV}hOiZta)t@Iq3Gpd&rT(P*wnGh(G-CGS0DeVkjA%_ROO(U|L6U3c}9)76+35Ns46eCEaUr^p4jW>%<7hu?JD#%daIxsPgw2>&@opB4asrpbMqkCdGmQ;JkN`hF2yme%KEG^b9hjG_uTnHA(-l*o=2{c<$+SF2|#ArFzCpSAgdlsfmM3WhWLdmJZ)Y+TDT2cuNW##524ZUJ7f(L>tUT{GRl0;+cqkDYLjTt*;$F}YdT}PVwTazg6NOzR1J?&RrfAx|tO3&1l0li9`aK75Vpa-|SX9|nZrpn%^k3!iPR)vg2FQh<{<LXT0wwXX|<WC!UJS9PPUI0Yd0EXJ)O3V=wI|8N>ppH@sPE*z5;Et26w<l{ZlT4oJ8dwk+Wf~iJyaiqAP}AvfRKx8w0As{Of7_+Rc*PxLvc*+?`c{E0wK}hP|DjQTPR)hyH(QIp=rpzrYMRq=uw^_JrlK$oi5h*X3^2EoYu@BI5|PnCfOa8(V#UUGuG%LOqDYq`k33%`E+gZ<n~}}A%*&?l50QXu^yJK{oc5~TRw`PSgTm#6o6J3}`NVmSK)w0|O$_qLPvGa*K*Lm8GW-&%Py(skInjGen#xW>!znCe@aAXZ+ygd`8!EF-1CxwV;1s%x!(2<=IGquvfAJPG=bWB#1IH-<3x@ga433SVknBvFPR-8l&(fSFd_<8kYJ#(3A$OpU)7(5aA%n16ggD7Afwx8;OTt=U#bb?-T%U^JltJg|KR~rJ42iGTvIUG@{1sNrfun>heL2$>Ipk~tp+}o$K9eS2RGN&ZM@lvU^UOeBTA7nfl|E~zugp;^N5f6kGi)BuzTj=^8lrh^tz_yCo%|-A_|F7=R;YeK&8A3{nGW^*fAd&L{NO6H1mSg0<4yrMnHndu%*lruy2HE~mRNOgvxE9!5fkBb9OT-IGYJZyis=`&mZTxd-puPd*G`RifVR$I#(NW>Hurc7Zn-Xh;3`dOc^A7fBXyb6K0QA5{XIGWPrLK@1<4WM<=WJ;h3>PSk+k)~Kbvy#Ze67d!F1JLqf^U@mY|ugjU-J0FEESqWU_6Rp>?znqA}Mcy@<<;;@+gXEGlOcER@PBF7@o901sk9*K~t-g!yM1ykWrXid&anM?Cz1uMRU!=^~(luP9rE29%wHKv@U~WhtRuU;)g3MDuAjNomK;3d}wqCo6s`6*r1K&402?t2Tu~o|6Z&&3!;oZ3aR>ywFU#R*VjEJZM{BoD0B#-1m85mu-h6V{em4O^2ii#w+B=Y&ImdtwJXRl!zha9}5~)S;^!j>M;1&ofQ_ZDfI%tN(N{hE4NV06`;QwAz#61&ZsrBJUo8~V-nt}cjeWuoDHkg-$jM-mVrMTBLNi<f-1tDr-ihw#l9seHrX;q6RZH<3K%Ti2r;zPY;%a0pBYC!zrDA)%?rVHUuY^7OV$v{k%h)zltQ{>XRtyst~<hYi%?e*+fK|t1V*D+3%Gv8ZCBqEbgYZ8WN_-w_XSrf1YQP-9~}L}i*z^0iUK?jTSN;~?Kgm{7}1c8G@t0EaWW{GSBI;~#P7w$iTYMLyEaldj^^}GXP=!3pm&X4RXkQr@uB`K`z2Xn=cD~HoLsx*u(Zr#WO>3S-Son)seI8xsZlM_>WLOfnYOXAQR*Ib$O{ULB*_u6f6B&}ecAyfR~zCwYlthP9WD<Kz7k(|9hR+efM<@(-ww!S%HSC3Ju5SnQlv~t$XOyXSB$bmPF7M3$;PEN(*LEf2_wuL9N_05fxUFZ8ZZ_`yeau-TFo4WYz6$5hM7xfM7sxmpc8OMXx%njp2m>0V8o@8qy%W^{1U1+7|4E7UoQ{+6F+jfdNfMc4(L-t!SX0GOAtY`f=ovpq(eI>KnQ?U5kt2$p8%VxB_VCXAZsgmql$?HTmr@(sr_x_zr--*%cWcorcB&QggAH*$2N4OwnA8OVHOv+3)=g5SwU<DDvyiX#nh8-F|ecx)4rTT$Gn{&pJ4e|j&_KL@iOsk;b)a9?rPkT0(!K(VJ1kHJHD)ErG0u5_mJj^LK;*)EHlPRvUEg#oDNw*Z;rw}0J~0?ebIQ~{uD24uxAAmoctJ8@cLjKC`2$iK{t>g<qjrK^7Gwz^?O<?>B-A9Q&>^n3pwMQOgQ%U;GpRw&aDc46xC}sNg-cNQ*#ME>t=cR)q#Mc4;@X32Y5h2sz}Qu%O?KdEwEFA=I&%SXxL?_&AaLPplOEGwWb2~Sx20Vz_~W%>PL*+%<JPV6B#x<GgilTq!*;b3PmYy%B4hDA^s$BMgst_s@8vWB5g6CO4S|4_gF`Uu2fAG88BzecveljqD}quNWc7mTQC9%#g<6>jP@-`qB{jA-I6=j^lyuyFHdKXsbgmu7Mgz0+k=4L6pvi26&7n~^ZEv>Py|bfm~n%Z_9wsA#)64r;{^p4S^3PXo7B0)h^`9TLTBc*$K$7-)(Y$ens8bF)VtC+b*B)P;DUyvL{%wyi;;@lk%|YLmTPjRmXiN?`6!TaNFX_>J0ajGz~V74Ee&4A#tby>g^E1RJl8{DU>+ICNtUUhnT&pwxQS~PbDuIzrKfLR8Qd_N1x{2qspL-xFgrvbov8CFQm$UTIv<+hFuu6BSdc63rMzi9n|f6FbGySlO@GMxIQMsNDrJklN!20}R!+V6n?fmRQ;ZMIMdZG2(LBKP^hHB4SF?&;g~{KH85oDKep=$9lsQ3$>30M$!J{*FC=A^8|L)V<cW-`ueSf^ByqefjZZckkWSqQUt$`D`G7)4m#E9=!D_zkG8yIbwC!o0DHBSLsGx>C4VgevU&3;$qC%C!Z^cE_ZQ;0UpB@E5DXQ}ikNqPYzYp>doAY1jr1)4-NQYpXLFq0=B*==ieAe%FKm!~&Pc*I<-Ne1OA35^HC>j3vfP1lIUIc25fh2mFqQO*pv0qlx)8xMWbGyz#KT<R9tYT>Xao?*&rqSLZ)2KKB(>GJch-Va7rFsjg9ZZl_=Bo}bSmUdV8nq$OIng~REVUnIwZ$2=f*|_pD>Cl@`>&LIugSyyORQR5~)$K<io%xy87eEFkh{BiNA=emOfwX448xP+mCv|%@^6GwZD!)YBPp<?U3iMLxF8bZs%mqX$JZGr%b(Y(JG;QOD$sZ<TP~Lx2_~>@t&sVQ*s!C?3ri{pDP!otBhA+cM*_)6+MY#Lpnrdk$AE`Ju&khV7tR%^O!G?77VFs&sHy^TFUb=exVA5i~T>d+k6;mz{O+g?kU}cGe&rq?#+%YS{wKfh}+CYu<#$!f|S0HG})APBC21o*9nehN_R@pQGpJ2QEK>QP%tDz%YH0E!rV5-<O4`|mG8Vyy!iDD*A`lbFt(=%%=rwx}r;>B~dd0`ui+|B}jI+K>F>GZO4_bQ7Yb}2=iRzN(~0ccpm!d-e*a|6VhBXyW$;7EsAU+T08QbLbm-E7kg%MaB2Yvj-Zk>sEOnA9{lHo)hvVb25Mw>j@}=r~buxyI&~BXKB(=Cn+&i^&IUENF^x^aW;VtPPKC>d1V&|MBkQefaYEN`G}b5s=uwyZ?!}3L^e|M6z-}tL`7u$R*NfW8*vbHkZ4^#t6>`?(blTnZW-)$M@o*NSuzxy1aAe(V0_&2!23@+=x2-y$v}q{i7}@z&Yy!JVTiN;YNBIl6?AOlvB^HGw_HMsAfRm^aJB%I^+Kh&Ya#1<ORgYc|f*9Z)B0;R1{l3^Wz@=AE2__ga'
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
    trace = _TRACE
    end = min(len(trace), step + _FRONT_RUN_HORIZON + 1)
    for future_step in range(step + 1, end):
        distance = future_step - step
        for order in trace[future_step].get("market", []) or []:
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
    trace = _TRACE
    step = min(int(obs.get("step", 0) or 0), len(trace) - 1)
    if step == 0 or step <= _LAST_STEP:
        _CLONE_CONFIDENCE = 0
    _LAST_STEP = step
    _update_clone_profile(obs, step)
    if step >= 717:
        return _terminal_action(obs)
    action = copy.deepcopy(trace[step])
    _front_run(action, obs, step)
    _terminal_liquidation(action, obs, step)
    return action


# ===========================================================================
# Market-controller overlay
# ===========================================================================
import math as _math

# Per-step remaining sell volume of this field plan: units still to be sold
# between a step and the season end, averaged over three self-play seeds by
# tools/measure_supply.py. Realized volume, not the plan's nominal quantities --
# the route's 78 quantity-1000 SELLs are clamped to whatever the shed holds.
# Regenerate whenever the field plan changes; it is calibrated to one route.
_SUPPLY = json.loads(zlib.decompress(base64.b85decode(
    'c-rmUTW`}a6u|NCvS&Zo=lIIoKxIsHR4SDwKztI!cjq`s)3i&{#IfmRNB;jFnYOVyj&u3*@cL!-xO@2U3#AbdK!6K(z!hc(U;-E+%dq}7m~i7<VWu!BOJiB6%K}q|vhzuO6;$vusmt(s0!T;4p**lGYdh3s&|F!T9jDzi7<#x7dKm~cwFk?{TEJ<^7<~?ga#c1=%O$0n=)cLtPwu(gK1094Lr&1NDx{FV#lxq^?RFE_ydysv$8j9Takm}xWPK+yDO!+CjFxO|wCq9}^~z(nd3oGzXyqXV4<0;t@VLrBllAxA_VM-OYP<bG6E<j?%^72iy)!BgbPZMR(ouT}Db!>M^z|iHRLIC1g2$XmXTu4swU-6dJlec9wDk|_E$I_!Lf^NPiv%mY@7u-?*`nXFY4e?2wSoUOBaH5Z!a&^T*IsCMjX}K9dZzqK(U;YF^Nm)a4g|-&ldKgQ1kz_JUW%`R!T6k&2ajvoKUqCJ#Y2`C9LI4N%jQcijTSXIgFN-0oXt;%Ol3M<!;mS=Q}@d7qA*jcV9HLbvx?V)1KOdwC&tg~uhrEVBN$^Hak_brK%b$GDRUbJcjIjXvrxeiUEqO>IS)_RhNL5e%S6w7D8Zb7vNSF?_AmnYnaoT&zqmYT>Aa-tA+rfEFCT=roiKN@d0wL@oUk9O;;oYLvQEN@0SY6tUWlPH4RZ)#A5G_epX=}ZBP4Y`z5VL+b+cL1>hxldRk8b49hFobbkcp_6g!1@`{InAyuwh|>u6P??nVezSS@$jY@RN&yDTR^0Xr*|p}6pBgX*ptlN2qj{LJis+$Dt!#RrDfy!_;GyqCFOAAVkKchBqRpQ~+r0S_I8FGtqsFJu{)0Tv`{)s}uAzknNo4M?Ph(Yeln9T88IG@*Y(Cpc+*5Bl2l;X#EBI3cH#p@;1-Be0<cNSZ5r!!>LpzWhpe;0QQI2c84dfN`lWp0c{Ec!y(2@dQ2I&{a}3ofi-f5baBATsht+u+uHMqk7U^*F$g_;~H32^|BXT2K{~hS1JsUNobmkspi!%@$E1nHJPEfDOtZ+rhQIZ&#b=v!B=;pL$ysAs&#Tg)lwPid&CnmN2%o6x8B5kXc0PB&c{bwlm7h&zar(`'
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
# Shop instances the town will ever unlock; the draw is with replacement, so
# this caps the count, not the variety.
_MAX_SHOP_INSTANCES = 8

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
# Live since the drain model and _SUPPLY were corrected; both bugs had pushed the
# glut term to zero, which is why this knob previously measured as doing nothing.
# Swept 0.75-5.0: 1.5 is the peak and it decays either side of it.
_RACE_WEIGHT = 1.5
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


def _shop_pull(name, item):
    """Units of `item` one instance of shop `name` takes per consumption tick."""
    products = _SHOP_DEMAND.get(name) or ()
    if item not in products:
        return 0
    return 2 if len(products) == 1 else 1


def _remaining_drain(item, step, shops):
    """Units of `item` the town consumes between `step` and the season end.

    Exact for the shops already standing: every instance in `unlocked_shops`
    pulls one of each of its products on steps divisible by `townShopSellInterval`
    (4), single-product shops pull two, and the town center pulls one of every
    non-fertilizer product on steps divisible by `townCenterSellInterval` (24),
    flat for the whole season. The shop list is drawn *with replacement*, so a
    repeated name is real extra demand and must not be deduplicated.

    Instances still to come are credited at the mean pull of a uniform draw from
    the day they are expected to appear -- one every three days, capped at eight.
    That is the only modelled part; the draw is seeded and cannot be known ahead.

    This replaces a pre-cutover model that ticked the center every 12 steps with
    multipliers rising to 4x late in the season. The engine does neither, and the
    error ran about 4.7x over a full season, all of it on the side that makes a
    product look absorbable when it is not.
    """
    if item == "FERTILIZER":
        return 0.0  # neither the shops nor the town center consume fertilizer
    instances = list(shops or ())
    live = sum(_shop_pull(name, item) for name in instances)
    mean_pull = sum(_shop_pull(name, item) for name in _SHOP_DEMAND) / len(_SHOP_DEMAND)
    known = len(instances)
    is_center = item in _CENTER_ITEMS
    total = 0.0
    for s in range(step, 720):
        if s % 4 == 0:
            expected = min(_MAX_SHOP_INSTANCES, max(known, s // 24 // 3))
            total += live + mean_pull * (expected - known)
        if is_center and s % 24 == 0:
            total += 1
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
