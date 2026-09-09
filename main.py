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
# Field plan below is the action stream team Ryoya Tsuruoka played from seat 1 of Kaggle episode
# 105183038, downloaded with `kaggle competitions replay` under rules 2.11 (episode
# replays are public and downloadable) and 2.6.a (public data equally available
# to all participants). Episode seed 1160306773; recorded banks maxout 130519 / Ryoya Tsuruoka 130322.
# Behavioural provenance only: this is a record of legal public play, not the
# other team's source code.
# --- end route provenance ---
_TRACE = json.loads(zlib.decompress(base64.b85decode(
    'c-q}vU2hyoa{MoR=EIW1Prq@cIZHV0QlO+8oEOAm0iR*OI6tiYX86CGT5@K(J0l|^vzn_tKZy{B(^b`3Rhf~Ikw5*<$-n*b>)-$O>&ZX;bn@};)2EZi)02Py<v;)Rzn=c%>BqnS^6P*6?Z2OX{^{iVFMs{{<HP;iFK<4doSy97ZSS7`JwJbZ{NK~*m;8AD@cCW-EuXd@J{<r2?E3Na`J3;4eE-AU*WbLk-#vY8`0r2ew%d;{zj*ilVSD2K@bz0hZMSca54~Re_Yd0-_dh<3B~0bh{g?Svo|fqSn?HZ~_%h6|-}AC&$9eyBvfF<8{QSGwho|eXc+la4&$FC8@%X*$QQv=g|KaV=PoMbw<?FniXFadR>{*L%!Oxrw=)>KctueiqQBId}`j_f4Z|=mDg2{<hoBVRI@Z=%Owc!tYn&6M054M&3&*Dw6m-ez=z&^nD?gz2E`@DTv{`A|sAdmXf*G(~d!tsxf-@LcGh5<gm&e;PF8zx`AXm$FPLA%q76+iU6Cj9-({={9q!|$Yx?>}lS+kR_@7gbuU{qaW^Y5Az$BC+=p7i;n9;;O~>!Itg$(`;6YOB219v1JPnAgiU#xi%HBSl|{~Ws%71czIN7k&fTuERt~)mlkRHsM-|ruUq`ky6@+XS>{5?W8&~8mu^Yz#t!3z|JAs@j>CHSo$)R4jynA9%dZ@xd~^Td!}iVRpZ~Od`27CE`+r#;MTf6~AFSM|+q>mkNxpJ_c`p7tF37=CpM3K4Z0|XTIACM=&d2+NSxWMNv&Y0G$`&`7Y48H&q(fLhHfnUB!M?X=m_H{hW$#=$e$DF)6KvpTOYIGJdD5&r+T-ysa#klBZ@|#Wv+i;$YuqkFwzTq1H)1FMe}_`N?N2Wh5Cf0*IbO1{pcZ)#li;y&AE$?cINA5O)noClE<VrjcgPoNV<F3na1O&)AuEhv1UW)`L0^2AlK%)I`?1kl>$#4-c0d_>G0|Y<<PpvZhP(g5cXtnesk`CveRrZSYhe!qT-Q)1ct|5cjV}72$pQy=cHE;Q=CJng9l}fD0weU%O_?L({NQiAd3uBbj7_c|`$B-|YA;}hX`91*v8lCSfmcBp3hu^+W{>7>#bqs(<KqzWhZ_1FzQno^LZ<7{hrw%4DjsLVJrE(5-akhJ=TFgJPToUslTN{dYxxH{?CEVXj`@U;TfxI9FrS-Nz+U22liZE*Ja+DO^x_X_ZZ?5s3dcP4SvKnU6Is-rFM(`qx^nv1_TvdK3(E`&P8@K#!ed9jx|bIKKFr2_5c8j*E3+|OnTAJ*f|$<i)pL-g$6Gpy?tS}55A?kP=2=a?FQrn*2iPxYzrrB1N1oQWyMZfaJgDQFWz31PuXb7W)h7S_v;YtHpC>!&<^Ml@ez@CxzkPW4>kFDR4jV<UXtBf{Of|khMBmAu)AqR<Uk-Ltf-!@rWjL{Orr*#qBPJl_{yRbmqyl*DyJqW7B&R<a?~k~D47#0f!~!-OLsZ8lBnRTuZOT&oD;@P&zJDzQj2pueV9s{b`C|hsE6l}$$ZBubeg}%n(Svk5I0sqO_=Dlj8#jLC>-sCIznmbAos}$oo%TY2$A8)Xb`DvB!?2RgUjY!SI9V5KJ5wc$ERKBLOD7H{MYkNrCFA*kFOK}m^uTr|!~93|bg<nAP6vW}S&op$;W~V^d>0f6L__Q_x_1P%Dy}adZzsPCc%~etlxuo)n<R{Pa1!LQ?r-CXZO^`c=BuI4P9IiVbFf0m6IuyU`bq(Yp>I(zV3fI>lZR@X4!+F=xu-e8WNj%+spcO;_<Cr05k_P$FQbjc@#&pX@d}EIS^Dl($VUM^ntNaJqQ4xu=#|@Zo?uI7)QhW@fpJgC<0EI_4fLKA3IoRhPkoSNrDG`}W_qJ9Skv&4@-x+&?#OJ+AIfki`Ba-RO)JUDe`7>OyZieOzf~g+Aw~(^!a^_(11MvKV#j{{-P6VN_5>$lHu0M&5j(!a<9Zx!!uZ3%ShLSGDB&sjB|Z#{@nFf`h)muvDfEmF4A~g!=$(?KUIogI<62V4@sch_)mb>J(lavs<Nw5gro^$*36UFFQkx4$mz9EeA>}Kk5fa}u?j%~wlFd1M^%{xOjP$>#@5B`%@t9r)8tY^oqF)dVlyQ(czyiuwM;^#B0+c*Kjx6_=DEcvJMGqz0TEHp@ftCdw;<Vc>_$WiiUR(`Y%0hxnKdu+wU}Ozgl)fdbm&k-wZ?C_OlT8qI9`oD$ixuUsFtx^6ea3=vGCK+Rrhow8mm;X%6&9>n6stjcCtBUC9IaaTEfBc?k?dH_g;lak1L<bb?-IPfwo@m0cyadF;h+N7D=j##@G<;?<Rz>=eQvB;UXMr|pO)Mg$1-P8@9dAwj^3wECGr)sKPy#FuTWDQC#2%9JYb`&L_f+X7FL6&&IqmOZvdd~uAs~1WSOKmz5}aHy=ZS`y}ixlixRuN%LSS|F6tU%%ejtxH1ewPWLpd^u9S0L@-hLTp3IoYizt`4Hii_|6Z$#J4O)6CA_Qlg)Jn|P3768$&MD+jsh7~fuc9MQ{>O{(D``H59gp1j&YLeyHEuU5HerOu$u(&0zh2!#Osz%hQZW=e5!b2Kqw+(f9H%2ZWeXCmR+KqHni|d$o{psHE>T|aLLoU$@IOw*Vrf2>vB-gT%eCaGzL=C)?ZNvS>WB9q{v2{^wHN>ry_~v7_y&&yO5mldQe+F|QVSt3lMhLKQRyrbygB_)9Z#ZViF2LL=XF8vFONvn5ItF}h$*n`Ho9;+ZxK`I=Bng`xz4gktbxblds$SG{l+!DV<pc3eSu$2R4*z)!J2lavM&OSWjP1m@OVA6J=RqgZ9OX_3ZTeBw*&E5BoPp4&6peMNWdA^7ReUOO=T&YhH=HO!$n9=>SbI%29}k%Q3K6RS!b5z>eXTh0QGeWa$+#Gv)&P<eOu+jZvNhiu~4n_VrnB?f5JJm7O7C@Yzg3JX+>+TB4ALh?b$r`WssUtYrXtvkP*vb+KbnUX*C7*<vpW_)+r}41$pw|mPR^f#Yl%hx>?o^#>Qh)@~+o7R+-nEok7d)5-nvUkaDY~^G-F{&yJqE>o%CztN&EbxLBlCnr!B=T%!CoY>B{^0I^Z@m2);zkw_X~Bs6=KCPp{t(2Dt#SIHq{4C3Q|6~Z#sQ-T{2c-aZPYeH$iVRZ8wavY{dz5_2F*Tb_=gwxvy%hFe-M>h8Dr5WULa>qUy2{At{7Xbkw+h-}Fby?yFm7q3CMl-N-fcXFqp$L9-gdU)|v%p){t<c=fwr~4s&>;2#3awJXu~is|l68~YzGrVeEfPYZgMo2gPvT1%fN{hVF-CTU^J{1<lp>Rcq-bM0Ym;-3>LE007l!iZNGGEo<1b1+<xV)5b0<a~lZ&(B<5gndb=75AI+wRR!EFnR*}Tm_uO4?A>xT84)akn%<UG4S#aMrkrnbhQKr{l^eL#~;$V>2qHupu73t)P~FGJN5>@fWz>^9&$U-mPr$Lx#`IDz<az^5TKs{CFZ9U=9k!N(X^!;utY&INcJ(B93EcaHG9^m@GlYmE6Blh5Owb-@qi%M7nResiMV5yopVtfzl~{x2)6UHIbwf?2M~`GtRaBXAiE4($y-MFP<()X|vY*?9#eN0=6WkHnXV)fHiJdIo#hA+zzWxrtv5uQq|d9lg%w!tvP}dNuI?29redh$W!NPGtcKX*E3bsurcHZ|?6uhB8gE(};9CDlrnpD6AT=^RmG8!W2IV-8GsR;|~tK5uyZOvXmPeW{?CKf%(Iji(SD1V67(MG9;Z)HnNs;;eg|0Eygr-VbwKL=**te%>nYRiebY%DC%hU)OI@g0+zh9yvYK_3{w;XlPxiN{ef%H2dHzb%Zzof6<d^SfHT8648d(mq=PoN!{FIjqpJFLWrT-&#&yBe9vqcRBsGZ+JWC)20~PO*0z<&l1-@goz@d|-&TAs^=?c<F_EN|M7fbOI@(DP=QQq1ZkGqa@kKsxYpOY1Gf^+nDidI6L58_E&Jr;yHWilffIxh`L7@^SrYGo#g)H2nqX_$YGT9%|Fzy?tJO_?3#bgWUdKn({#xHT)6Hn`2Tn_9KB9$bP~vA}V5YyR8x8ozoV0hzKWm@;u%{U&o3zG5;&-k-Fi*IH$C$>+g`8ZY_N!Nn$LS|J)?3VysH-N;G9O5d4g7(3%_R^})ZMT?{g!N2^-M+R2vWyn+&n05qMelRArB_U0yK4e;+rvgHHn!99<u5`GhiJfM0E!pem9gbTX?^FS}c3-fjeJ#rbV`I04+LMddz#x{}$3oXXOQ1wqss(9jAcM%x8QKM>&5y6if4Thz{1;2z;Ie=XkO~Tx-<lx;7qtWl$Y<0lI~uumLHpgN`SeDK1~_UJmp4An{$PQwKj(p86lK?!e{8dC*ozDF^Gc~VtJ$Yz7zJ`ZH05Yb%e{3jY3*n<t!v!2Et$>YAc?jwtSh1ni@qsE+3~ykBJeC8J2cf}Bs$Y7-7zREj?bWXapYyJ@w9DpwmZIxaNhZ2Tfxd>>=WX7LDFgGl*h!oXe|hY(TwdE3rZe49iw*JYCR+H?QBmKA1588RKjyuJHU}tudE&c5CL<XNC<#cEg%ozng(}dd_){00s~u(-)u8V<pTK0Sz{20F%)dN(xXZSi*cl^DuPHJbUK>WvhFKaJNO+!QN(kN6X>_!I1n5x6sTv@8=V|1+9inxN9FCnKyq#;j}1Gt^a2=3E2yi*{LMT#LeQlH=dw`8?iJcAl(YGA7q40D&H#ScBb0%HO`u=C76-q_EH<+yzFRqHw(7<2-00=hjjWlerTB{~(07X0(|}bJ>H^{bqJdhOJQbu?R6U3n&Zsj5z+y<UjXC2+oNXoqI@(+aDn<QtwaPPdwtJF+z_MuVb+o_2(lj*zd08J}x0^vjQ?k8Kug9^QU8Cuaqe&T0H+YM&R>AAYpjt3o+6Ve~u`w!Rf><y)KieoCAORb4E~HOjC#VYocBL?ro|!BfO|zQKkkiqNSTFY7$61+P-nUOa0)LlF>hk;|Ds{4}sX+{WYxa{mH)83f$0ec$%3>Dv&D6y@^|Z-MGysKR(1FBdz4KMsEPfgCU1VaL3QkZ8K$!0x3-6ArtTnj|0D&nr(8Y_O2q~pW-0#Cm)Otl?_T410dzFN<fH@edY8J`dsXb?g5OG@sBY+{2*RgZ02K}DSXAGSv81Z&QPcAbJwDoi9TY|-d2}a}Xw~--%3@FK9noGn^3;36b%VCX)QTr>HTS0??HGl=eRx27FRduwBA}W}jZ+Wa0fuu&jtu-WC!h#$St`$_dGq`LRg{9FCW^|bR?4p^qFl)9Ka#(E@(@RzUR3nWv%4|{(pgcbnr%^;!0F#x*#<(|xXiF0&7DcDkBRod-v>ZQ2%SypDV&|xi;Wil^C8k$q`!-9h&7rTE0-iYYS@HDmocs;4go0m4Yc?%GJR{=1s1!m*^dL$*rcvi*?LW1&o<tq4TXO?KQ8B{}6NZ9U+Mrj_7H*7&M$}BB^HlXFjyJlpVa4mQ>3xM&6f%8Nh-f;Ig8RYL??zYGhN}S7<!cX(rmwT5BQ7zqQML&aA^G_=8;crPB@hLonidOXZnD*ATEsM{m@WU-EgCdr8~ZkaxI!!o7R^>h!=n+~eBIu@|L6Q<B<4zC7`touS*c(c?WgHnNS#;TkO@hsUD(>vL1p~~dV^H9!MqP}??wr}X9ccH*4yD(2Gh{-x}0ie@BdUz$cj&ineQ~xQ)B2**EaH<iY-6LBs+ws?1rnb0T^zZmg;uPg29?Xn2a(ha|EMH7xU^e;zk1Z5)&XcC|Xk;tea%Cs&yccD|6LuV95ZvEat<lSb|$g(NQ~7e1sOtYjL|Q<iX&i7cPZwpVnunhg9S?D?WKhz7WeF2OQ2SI>$#0$K=LSgd+W(=&`57cZD?}SMR$@+imhge6ytftaX&LfyI<wsw(f^<-GS#FVNrSfeoX#6g<xyxvoi5)E|vEJgv?}E88p%c3Uy90`G|iFZQp-3jILd&7`dP7ka1PGL!BXo(?1i`GGzLj|QDOzwO>Uq{hJE#QB3ESSJVMxyok2x~MsC)*S-3^di09Np3AWg`<JlJx8lRyAzE%>Qgj*SpqDGteEt+FLbMRIV#c61WYu=rMLBx^~l!Vktb8&j`b>Sxfrr}H=#}}@ROT#Gm|_>LTMlv^ZsE4CK7A)!W93ST~3QJ=8EPm>g9oHB_X!MynS)m1GO)jJLf(}3HQnFe-`47UN0-)L0ic@Y+}0<wLu7avPZPVTZxSjxC*0&SO`;})GtCUQKiLB%KnGS*?q18wqTp|0Qwe=)I>1)#Vm}zEweVfm0d)^w~uY+#venqjW!IA<q(US5WB8l<Ng~%_P$N(;DsPfMux{)=}{pfCxC`{Os-CHHVT-$C1}kkry>gyFRihb@3Oy)-8H(<s*3T#ZQ;W29=k*jN3F`IvQ+ArEj%syx$_7>l#d%E_6ikNKtIH@b~6y9rk6S71%^jI<vmhn4oa7btkI-=i0Ud*GdDv?c=D8(Ou}jy*Mkkl7T(TkB5He+hmg=t_)%eKovbYpu0Wm)g_FC7%2f1p!@b0~szf0wWNaf>7aqcKNnzg8WtBD!v+EUHzx(jW!g>?B$J{`e2o9RxoOIG|Qd~1`YMPQ&27=E*B*{84dL^#{E2N_8T1KwaIucc!8uEG?Q!j+LY<xtgkO<$^)F{SYxvgZ#<TzNlN|dTBCK<k-P54YGix~QX6jU1`KbJ9N_MO$KFiiYvg${v5f(ab|)jt+O65(MM|L3@fRUILs^GjEfVIq9~`eiW`?@oc13yl$x#&*u`r*VUKB{5uw)^IK<JpI^##RpU+@OW9sdp{uyu_pIeBLQ3uEa4>cSB%cmVY({jK2>5=p@-j=cIszDZ?o++LO&)6cN_|G+H}Y6+i<0bj@;`fb}q|C(LsDJQ*2l~!(4V=c#q1HltdyR2@Q)w<eU_tby(0+9jisiC>_jym3|zfW%ZXldIy#)0!$!N;#h_Kq1RlbjG1IVK;(&_38;lnH|98bf&wbJt=k=Kc*58t3q|*RN3j-uRyr;Vlan57i?|~uvm>Cg7Ji|4T_4uu=?>QR2__uUIo9|l96ZR%9l;50X*pOmr3TByk~NMl@iG|q`oo9~i6uXWBWwS_p$;Q(WEdTUa7I=vQw1du*^yj25v7Zku2d<{49)36osJ}b$I=#_`t)Kbasx3i3~Cj1`##gKrrcKY4^$Vl&=jE{bfe^_q6KPVHJRMt?Rr?vXn74&*dUNh>u%mz^&BPP6_VQ-8!Jybvw|Dx?%34yw&GZexI(95Fq{e!xxg)EdYeiVgx7))bFM^DG~OmTr7Ya!`S)ItkTeI>!nwq4Swmo<(>zQCNj<ttlD`{r#F(8d@Qt)>DJxf?h=yox9#RHfL^l!?GZfM(-z2b4-Pn;Cqil?T<9wAIjR6(=<U#XPcr+>}+WH!Zsf1!1%kxb{mq$i##mA_XnZ%HQ?kmRgavYWpT_2296bz_BG3GWA16Yc+JXVBI;C5HOkYBy5zKMZ0i+SCcn&t=s=hZ?qp`{Z!4F(K2V4{5aqArtq{)(5z)Ue6;X;EU_608j#FWz_5+Bhw&R<e?jGo(EOHB*vg@Ef_CE&^w9<fS>bmTSH;J{l71i&8gk)k#7@V$y{aZyJgO6<W3YA*nRX4|Zf?dD9kxVwQj#+8*S&JaXnT->iq+SX?7xo|c9y$rwQ_tdvg7n?d+G9pv=(E2$KMpQTy2v}r+=LN@;xA!7UL=1Ce92cku#ga)|dWffgKhZceKK(ysXEGc;~?Lk(*SD{VBJx7bwfbUQNpZ2BIwD*C|A&Sii9pw2iOFb?}!77%dYbt?i{bkyHS~RIZ;pyZ#Yvj%2DX#MC@y5Xs(FoZFLG2O6Bw7GS<-J~1#d$T^)+^bxaZU@Ct5L&#s$fAsF`k(@-0M6l<ClPs{|GuCz>>jMw7TBVE<w6}HX1yY2%=r5{BG5N%A=WC)bJ&Ph1IgLOzvW9kLd2ymn<i=pvBZsPMCayu)=C{h({zf4OybBf@Cs_X8Ozw@gUk-TE@83R+=iHn+j>l#byNK0W)`4Gp$H~7R5*=Y=ce%y{lCAlr-tJl<XP>s)E7vN7R0SH9DsBtgoYcUXCSSN_@`)Yv%dC))C^h3NLA!Nk)CmSvEZsAR^STts-mxNTX(dc%=QT;n>Q2eShRmjTl_pwb(Gc9zUN%15dGxS175Vqb}7rW`XFMwoIHwtM5(@ij)F`ib)svn9fyeRhzGF;_gpO*i;utjn=_q6eLsB6=_N`(Q%9B0^w$Nrk;*U-I@!sC@pG<6~KiqR}P3Q%K~vXjKuL~B~A>UU~&%xYoR?aL|>t;5dP=)lbCe(v}XcrFw{pVIq&l%Bv!{&oET}z3;MJsM1E`agoO}+31be0dw>=fQS4$3T_+T-S$)=oMhj;=%$%-^DJ+_G-h%=5Rnm_-X9rM)Y_B`l&LeW186=08iH#$UQ4j?`>1AA^)7VP6OkYMFit$xBY+7S!4G++k)<p*?r3z)NlhqV>9RV4Q(bY76{$bT*a_tzG0>eP_Qhm}4YMGrDH)~=rC7GFpC&1-&xYUHrg=s|Ml*2=^sPrtaNb5IwI;2+87Q0X}0`<-ZQ0+X|q>53gov7Y>i%7SGk<sS6G}A@Ba!Ly*4G;&cq6(OLX(W2D1l)uLpz@4fdQo&F`i%;+g0_a-Hj3C$z?m!xY@0bp`C4ervj`1_p*2J1x&7pD5D2N0a-`Le23P9r(U0m_(MH~jLxH~3#^L2x)Jf`A!K&?JURY%{h#OF(UC@|ik|?4b%${vmRC`uJxzCoiX{uW>FO$U<a<CxW9cB<j|7zzQr8Ltw%7aO=1i2tQZ)irVR@dOdP?3^8DTbY%68>?{RL+s1`Uo`f&*Itro&_lIS_By|5CX`s$e%fEtfK6t;Gw{fK^nP4yqFc+#*fRxqECnMTQXVTo&C3MJ`AhBa(YM8cK}P2D*dKxP(}i;&-ldI9#~izz$sH?E-M-{CDO|ax^h{b$xy)&0H>)steh&VLeE5K>K!-Z5kziPmeLs=Zt(yrB}+ZdkD<omjGPMK0PsoWl+B@%biA~R^MZLNh)#!4A8TWXS6}iS8Q6!}x%kAU{fKrI-Msb9Tb12eEK)whv8LK?XXK9d8qHUBpfG6Pln;m(DtfaZwpzoWMW|~we)jN~Z)4zYH!#B#;45l1>_}AE?Q&91moeH8S>%|jM<4rz17T)NZ!_`-C4)!l9kL{X*rpKS%0VYBn^eXj?1C}am}aylew{xKFdCs*DC>6cX)Yk$xoEfu%d$%2u>BnjE@)z~Cccf}lUzhtAcOI^7z04iy`+{YxstMmJg2-Vdt78A?P3kJclFTjM2x29ApvsOqL8>D3RB{j*p>iPkVuoM^;;)Z?rU;Io?l}m<ob8j-o4To2}cP`WfrQa=71`*V=UG=KO@yEgDk+(Nb}pG;-ggdt@(v9p;+x=ipe7N!6gD~MFEGj{wz*3ArCO7KtWMN2$+`Oh(f4oz71piBrZ0)@lt=#aBC(0b8Cw9F$tFVy9A(^i?!Z3%%PU{C)<%sB$&47WsZqMY`xJyc|XTLs^+Np0-ct)i6v!l96U)9nv%fw%;;`;k=;~oA=oX41g?%u?|{~GUQimZOH`FWYHdmET`8$5UQQ9NFBD#Rt(Qb$jv2>M&Gk|>ZwODZbypyx66-5kO2YkOhOnQ6x9}|>E}AytmzuCXPh*vYXIl1coZ?n{G@p#ylhYnix1fD~P{3@cNG%bs63-0NDnUvpLdUFM>k8&V+AOeYZqG7WGDVhurJIv6s6IjwfmrEWf_|No8e@baST}0cxvwE+zka!psoNq!mN807Y_`0?ILz7gH>RZMPR!@JP!^I>fJbpX4xboF{2gg{D>Q-uu%1ZgrVvY=hM<t#cs#PsOYG1#<$|?qc<$8N6Zy7ys``C;Sg3$^qc$0NN)ESZa_8jKFtR!=&-ZUGxTh6r+cWE|X%;Gg4DLYu$n@GEb%OSleEQRedrLxp+&*QoPo!4F`<gSAI#PHQ(`!lhPS%)A%-U40)jFOJHRHUXqvBMvV3G2q6}Kl6!_gwIYsYRSp{wqY)z+-imy^>#WRV)D9Mpt(+nxmJfm#%^jlp756iIfwCq0&k*4M;%ePNG7mb8mwyR5F<5V(xWuD<tn)+t)>gwhURs-~sUOqy%u(ZiKv{3T8O`t|~uBM@GTMuYQQ(ngkyzI<$jO$TliP8K38qn4(dy}jx*5xNcXC0M5)$7(Rg>jD{<7_~TmE%rzRGJW0Hjb@CH6t}5=G7ExZ;nD4DHf|<I`aF5T86i+|Jg2RB?T?DpH=Z^ZR|x<PZJ~Z;1a#pJU_se!c{{XSCNM~rUCrR<q}|VNPpRWtzW!pS@kBExqGdI!H!Ar}v>XFof>Z@M&k!|`!<<lFlfi8^NRAn$Rr~!Y?o~<`w^_EkqK%)8aLs)J7W_4}AZ6vrY~uY@DTX&SQMrG}x{1F=Wgjz#V(6=K*vnY16l$`PRZk{SU8-J+G=oV_iBc`yGEL$-<+P#@kEpnn&{$8zg(+H5IBraZ$t>~P;ZX9{sF~=fPm!?nwqWPFF-VbA!GHBy)!G6ZRJ=aAn_HwJq(_iz3|k*!>Bk;aY~p=F`HWVy_+_3(SrBV2iNvU+M(cWAeFnPPFa~x-)Hxoa!&pe(W@m+lJEI~SRp5iSD`Ne2t}@4E@wscSY{3ysg4~uN5(hY>APq&f`h_OzbcT7ArX<nzaLPpsLmTTvQsH9;!fsv_y?V2e{j>8iFju~*6p6S%7peAeCpXLqt<j7NTJ)QQfOTQSchR!x%_<vpBGQq4^UnR%i;}6^y+?SmZf|vN%RSW_bywd2&Z$94zf&xzS<rQ`kmbfKbjj`dIy>Ve9^QrA`F8x-de<|rkyF+{aan6-#gd_FD>Se;zcxxh)b<1K8OZ0Urb}ZjjezkAn!#aUX#aa`#KKt{D`P~gSZ#mYDnYHQ?y!_LPsG<WO5^_WsY7v$ls?JO&Dz^Wc>!eVRCQit+s9rwD9K<2E!ka^%7%`woFELxJAc2Qm}Pd<?v%0@00tNZ1bp1%&^(8zoBla1UR<MqBnJ|zp+N~6Fx5ClyCYI9qSr?X_Lu$sz4Lx=<cEwp?NoSVZRyUZjbUEsG#Oi@z<i)$lg?aOQAEGF%VjoMzBONUHVEr$HMXmB2Iy6m>s}YJ>l}Vm>`6MRg#$LQS{_qURJMd*PV&4M!pc{}myJ6{bvgY^S-&L7iH5SYeiD%#>}>$7joOpAIHSXnB9rTI3YizQE4XG}qqo^L^tH*C&DMn;4x^!`+JS3w<7p0AW#(jmzyhn^xi6Ffn4?e(0aI;$cIyx2{_O>aPG5;cU-R}|!dE<=gv1OH$zNwlseJ1kIXXKp$PW|MKHfR7AasfQn^dywI~tz;o~y6M4+C4)FpUI2^?3l3-`mFCv%QuAQlty2iWu`@&mO-<IW^qD>!~N~h8khGvJTWWvTS{A3yMQ8w261Zd)8-1S3$T7+m`e!&TN#Ku+QqhKHxy0Rwwx`F$ucs&oa;AYM66C=7k(7#_G}1i9X3YR-k$eE_yQ8gL$1GB*IBT%uAIf7&Ga|=O$jk+DmswM&S%fY{Ip6q@h%$tg)ay3LhWcZi;tQ+MU67NvBKjJz;;q?G#6oe!V>71GgZZ9s6MI4VxThrp`)xA@yD@cH*H!4_oa#+<#OgMfrY{DBNvcdSp!P2P3DVYKM$_@}kfmRur;1C^H>#38bu!%A-nE$O0hriSH10SV1osO@mtkbMG!O*RqTkG3SN(1|TbG5|_z>zbpsOH5}HAq^Z#8vW6qHx$=dJUqzphS_pF$qm8lMMTfsBG<$5yS0%rXV=pvId;ViOv&+W{Hy|31mnj40Q|~TUhK3?y5Q_@fsC~t;VhL<XlriR6l&KtMdEDajU(s7RP}D96F7)_+b#fk<'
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
