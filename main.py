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

The route is why this file wins. Against the agent it replaces, in live paired
self-play over 40 fresh seeds both seats, this one is worth **+172,324 paired
margin [+161,961, +182,688]** at 80-0, banking 142,192 against 56,030. It was
chosen by screening 99 distinct routes harvested from band 56159091 -- our
strongest opposition to date -- on that same live harness rather than on a panel
of frozen recordings, then a round-robin among the top ten, which it won
undefeated (+2,704 to +10,298 against the other nine).

**It does not out-produce the route it replaces; it out-trades it.** The two
plans issue identical unit actions where production is concerned -- HARVEST
476/476, CARE 417/417, FEED 367/367, COLLECT_FERTILIZER 367/367, PLANT:WHEAT
163/163 -- and realized sell volume matches for six of nine products. The whole
margin is won in the shared market: against this plan the old one's shed pins at
the 100-unit cap through the midgame and it cannot sell what it grew. Two
candidates together bank a *smaller* combined pie (~160k) than two copies of the
old plan (~192k), so this is share-taking, not growth. That is what the meta
decode in README.md predicted -- the opening has converged and the edge lives in
continuation and market execution.

**`_front_run`'s gate now opens, and it still buys nothing.** It reads `_TRACE` to
predict a glut and gates on clone confidence, which is action-distance against
`_TRACE`. On the outgoing route that gate opened 0 times in 4,302 panel calls.
Counted over full episodes on this one:

    opponent                       calls   gate opened   orders appended
    outgoing route                   717            24                 0
    107937266_1 (screened rival)     717           693                44
    107957794_1 (screened rival)     717           693                44
    108017279_0 (screened rival)     717           456                14

It opens against opponents that are *not* running our plan, because the builds have
converged -- these routes issue identical production actions and agree on 66-87% of
all actions. But opening the gate is not the same as having a valid prediction: the
trace it then consults is *ours*, so it forecasts our own future sells, not theirs.
Paired against three independent routes, turning `_front_run` off is worth
+38 [-121, +197] -- zero, with the sign varying by opponent. Sweeping it against
`route_variant.py` says -3,480, and that is a mirror artifact; see README.md, "What
`_front_run` is actually worth". `_FRONT_RUN_HORIZON` stays at 1.

`_terminal_action` still takes over at step 717, which is deliberate: it
liquidates from the observation, where the route's own rows 717-718 assume the
farm its episode had.

`_SUPPLY` and `_RACE_WEIGHT` are calibrated to *this* route and do not transfer.
Regenerate the first with `tools/measure_supply.py` and re-sweep the second
whenever the field plan changes.

The `_front_run` repair is worth +656 paired margin [+496, +815] over 200
both-seat seeds, but that was measured against `closer_cleo` itself, which is
not an opponent this ladder runs.

The route this file previously carried -- Sufi Afifi's seat-0 stream from episode
107046935 -- reached 2002.7 on the ladder. Its own measurements are kept in
README.md under "What has been tested"; it is the baseline every number above is
stated against.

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
# Field plan below is the action stream team King Tian played from seat 1 of Kaggle episode
# 107912140, downloaded with `kaggle competitions replay` under rules 2.11 (episode
# replays are public and downloadable) and 2.6.a (public data equally available
# to all participants). Episode seed 706162729; recorded banks Mohammad Yaser Hussain 69199 / King Tian 165836.
# Behavioural provenance only: this is a record of legal public play, not the
# other team's source code.
# --- end route provenance ---
_TRACE = json.loads(zlib.decompress(base64.b85decode(
    'c-rk<-)|gea{OQPybt8=k|Og)OMA9(vT0D#EiQ&&7{~<yg3E)Gw;=y}DDAJA>FTQLo}nEh_oNlMocVr#-PP6AKmGTsfBogxzyIymSO4_Ws~;aee0cSF_3Gb#`Hz43&*vXJfBgF|zyAB*{_FYkPp`iD^w*z%e0qHQ>CMMit5^H)b`Q`0UT;3Hl3#7EzWnOL?*04G&p!XpYWU6{9-lsbm%nuU=j3fSUw-r5yQkeN_rsURJpAzP`-d+tc=Nb_wOWTCfB0^<`|-;!CawPP_-Wkg=fQjT=FgvgJU;5ngN~zl>EiIy_}jxiPu_I?;-M*{R}LP>-u2C=ckkc+{QQ-VpT2b6dD&r5M=zT^MRxH0!<(JazcBxkKgI9a?>>C|`r*xk=+g0<?x>v~JRSGA7e4HEZ=Zkv{qFta4`7K*$BVb%xz9g*JU=b@$z*m^ldh*tIt?sXO5km$rtKd-?w+Qfz77)^_CI}T$><H2KfXNqG}zW!wYqp%52N><XEYz{%Xh{jRG##>+N^<%UpkCmXNE@)GROb&ySSf5?>(Kvq2I>`4BmG-BEi6)PM2W|!h-VN8^$|McO2&F`_(XS3d79iI}Z2c+e?f)m}fTbhi{i(JT(<wX5iQQwPd{YMq^iD>>wCeaDlwwfRYJ4HbA|$Frb%bI|B-?q*((xeO2kf<Z+V^En8?j$eD$y?Hq9Zfoaq?%(S8KM~xf%(yZg}jHkr=_x!iVUpWtXeE)v;=Ht(Q+C6=I_x{~KPmj3sli(LC1~0JVlV_eRgUOHKzB@WCgRegC_tZ_Au9V%wbcQci>C{klJhaRT%tn{@G<h}XvUAp)c4Krd(sR`4VE&#klD%`~@|c%tCfL8T+Iv1}4r^=S)?QABIcIgU?`EuX@~($`l{IdcS#z`SO&4eQA5E#>_N%Qzq{87YAt!m?QanYkv3T_|N1I(-nX#zuW%fRK=_4SBJx{I+GQbnJbN28eghaN_9?hdcP#R5OCeCZEwOoliKXWwanvAruvhxV;1<gG@@Vkenzx417GRo&w&~d)3;XXHeh8t_o!vG#~oLOlj&s^TX=pEewxiOW`H@GRbIPh@x4irc*jxq3~t+7n#84U14Ijrn~00loT3S*wg0K|4mLxgOP-w2T?m?oPt6d`R979_Dg)gl3@H6m{05DqM$|J8RD&$XrAgJ7a~!DJtL(*TZ)%FP?cJT~|;7Nbk1cS)+b2;RBEqS0M9iCcfJ%v0<mzGus5ZM^n|kt^J-X;jv{3RnQ|@`(&}@3;*H{$x184Y90Ug8F7HnS#m47pT4jy=Ozzuw@8s{8zDq16o9z%p#g^SR%iv(|=))Pr)R3rzg09zcJ3QYgiD>3cEZv<*&%++jDaoTo8yPZ);rpz-lvI)G^~Su1eXgyP0LyIjf6Bc$R{ks2%jeW>(9(I`3W!#gGtL9OFEA)3dH7VYFpolH6wPfllCgQyimYg8&euVONzem-CndQ-oVp3mdf263N0Q9Rmej<1}LChGK~Gah_2cQ|lfR01P0j1axGz?D`qaB#N@qrQ{s)aStXd1n{$F1TzV630`F2JWlYHJ<n};9fdFSg20sVaWh7ryyxxH<BwI#1h@b<eK?B)q4VP8-Pg-)V_RU(!@=}SjK8&tCnvxicn+f8Oz6_h@E<r@PLG5ANe-TcAj4UqyYnB%A)0TbW{fB6Y9oV;u#wpo-}xMhBhiBQYi_ZovtByQms7I$2bcGUk53Q#Z+1^le+6qBc?Rlz^Ew952@!xR@WdkAIq1D-%f}X<uaX=vt{=Q!X!T<Ea|3@k#}ymJ?UDN`E8Yqwei4u*XXy?XLC<Vq&~_8C%vPv>#vK>t%;+`*CmS5Qq(Acre666i$gL}7%UPC>lMjO|1$MosTxM%bFS8DVCXzZmY2W#hG)UK_4R(HT3KFfLC4f$a+CCiai_{ugHQDNMXGZ$~bUpq~_48u9K0ZGGb8DF3CoKB-2e<))%qVOQOkI1@sNCl{C!RhZ9dA`~>gBJCPRC{FlddR(=lp;qXwYH7cO9n_;10q)z-%B?5H=-_0Rt?@$Yuwvj2=43umzs@df991f)6BsR8D&`bB?av%L3*ijiM_#d2jfmIF5x3=+FjmJUJW>mI9q-f~<UpB{me?4pU~nVWz~yQ~6@B@o11jCY$OU8Q6Hb1J&V&=5%u2nXbUfqH-{gkXw*8uf<>W@tjQ)a#EWbwXTr?0Ni4_>jk4dnWaqz?5`$w_PV<AlDT8_9I`nF)@99wqlv-P1@&1yQ^4^4vp>7w%s_OK&JJ9=WZE?KRn8p^L;hBChqqzwG7`)5s)8#o;Y9W#S()FqdYy=?3~f1aP!L&|N;or9c!ACpv!pZ+z`w^(_>l}z37wAk@!<5>@jKV{?lh2xjn_+}aIi<zUodx$TCs7aB!u1d$D*m3yT{DyYHvulDbVk+Vo@AjV&Q`G;)-`pe$&J;6Gs6XlS_1L;>KKju9S0!nq$ooxI4ry1bf3s<@B*|;2;Z<>Zu+1I7!2j-l6EFR252H;8kzH86&!*4(ByW2}?7_3$XXPBs0Se_33##apjAt5X{*?ExK$$KQ?&XwjWUo(&SC$i}yAgk&)3cLD2kp!Qg@;o0GLGNK;{oU~j?CESjH&*-<Q$jrS~31%{4+AMu;m8Rv=1L*;~!^Av8LT!qD)g0d53t&D<cylAX#rsD(-L@G)-VkOal*lhmE$aiIz7x?9QkK`C_lRv?+-eH@;fW{Fkwc>2`pjTf4kjMM<`*-jEd<<V{!b;9(KRo7oorb7xb8XaGOecl}W3&$d$w3D-^)xPjj6@Wza0zAADKlCj%`td(>C$wgcCc}D568X3dE*R(lTp!{jljZ-U@J_RK$Vc*rk^Miok<pCoa(G{NPG^f2*jzuP(_zp`@N;;RGkp-bL(O+z%e1@QfXTWriG7uPe8c8fz8YeX~k3a&}_)<(j>sFQlm7*2s^_Rcf&B2os%B%7<uGc69V+Jtia5qnE?p7T58G1yaYU}m<V|O^<f4UV*~&r-efnfr~q-cF0|1|iHvN&8NZw@mjp7?h=!C-v|WF05<_uREWHz1oBS3?b!lj%72a*pOwlJq!<d~b{?Z}39^n&&W;A~@O(0>j6;yEuc7JqLs`RtC>x_o18GCgaiu8m&=i0M&!V0h*qmLcW6wMhDq6#p-R{2><1-Ru)wILSZB<)N;Fk*g1<IHIda5k|`dp4pbyYFQktVDK&MiPC#stE*C4glbqjv2*UE?k)`%MmT(&Y(mvttA)FsxCJcb_G;<5oz~Sr<7L;&-y0KgdpT<Q|H03C2BiRl47c`;Du78!(WJ9dIn&n53`q}x-H6@Of%p(Y9k^+glO2yD;JCkKJVF`Um@+*SBb}ol*dOL9GxuU`=qs!E0nz|A=d(N7Ung%QE{Rps2RI?sLzaNGN_0q(fCYi<&2&e&-oT-wve<NylkT^49eH7RraNsg3P_v3a;_HB_S?OEhQh=2I9B9C_eb@<Ku^&jHGP}y(r4JQit}Yp&$<x{y@#f-=;_4?C}vl#;9`}K!B)}x^)=$8KO%#^_68E@cToiLXu3<eoCqeE@a=u2RcxvQ0*gmlt~C=M`)%~3(oLoJ4z6g>T0H3F!aq4EGV`LC!j<iL)2$FR*t(xlyuB|82ka=SX+KB-(&@rE>BL9yh4NN0HHsi4*|mACc*twes7yxs5kzRPU^c38x6K7@40u*b7znB{d!&DRUoGpwVKkMS^oQUe0ody#=0Xs8rH#Rk)5*H=aJcT>W%E{h{NQB({%tMIrk1}k#8QSLO9Zfk36R1_!&3*jS0kXt&2(1`8v%h%7A?*JzQS6I9a?Rf0oUv;BVv!dI*V#3sfh-H#Z*1THfpYK4&J<gT)BmTquIzEWaFp=O#}U9Ib8z5ERt|=6)QSdfz7U$EiN`^K$C3xHHVm1POAqe&u207T~-CUn2(dl5EnbHyd!bY>aq4h1FtJaVI$*BWaCy-+Hb~jB*M_Sv{$k)zft<{KoHqNa#aZ-oh%v%ZlqL%030PDt@7`))MGvQv;9+IY<b=V?l-)xK}O>bcBv1vth;4<+%mL`OqL{6Mn)}){6pPlg3_=!n&(D+JM7j5M0ArIc$@sRLHcboIX+_iP2Oe!V$RKa`NPy=mRY+b7RYwW>Qa1s1|HsuEpEuSza_W<4GEIV~0KwUopJBqaAa*%#Jao{df{>B5KE2?Y3@_zsOi^EFb=)>>U|lu5pz583Vv;L;gDyOfV0vQuuXV8UaAj6)T?BnHG{RQbe~kXPznSm#XLatkLmDNDdedNjYFHIWHL&Pd>@%o}Sr#LQ7fV2}`~4&B1cq)G6PgGdNLl&cO0F42fy=vpX2k9)}7neuKIDmlX;S>nXz4?L&-JIm~@}Gwpl+nj%TFR!VkFH(y67^SX5_r5B<znEE;Mds$)#pVeud$4&vv9z)S84Jm({&p}Cl&P=3>J_J=`&inAPx(RGC(5efSqd?cRnIWuT?8v#t!2bod(d)XabfX9$nxTWfNYe#N(Ich|P8D)1Wxc?Djg}!Mc2Hf5$}mLMf?^JXXp{d<c8w%)m~(nT#S`#y6R22`RFS+Zsak=Q`mosIuY95^T+hJKpy^wY1G8VI`h~ryq~%JggEu$5TukgRzy(5F^P1>AkJV1-8AStLM)0?DEm~)naRHi6S+@>0DK91EO5EC${5)CC)>I7!t~RrfQ(dZ(*8vEA@elzmYZa>ogJLhbj0#!I$Xa~8fmov_2B!4LmuS0PN>h26H1}n(d@+!WXJpG$-3ev}oK9zL27r4wzBD#EukBvjB=#C)ks;GTX{e;jJP?12<e~hAHa`eA$@=Q7-HQ<wY9t1txNwRo*St#P1l}&@Wojvq7>mv~3Pz4#?3(MOH*4cqX*DPgku`N&j+3k0IjY@22itItYbGRR35z_0ES%glVp-+_qVI_#R#KISP9Pv>g0Zl5`0UzZCOu~39Ok|%H-(|u@|v$ajST1L{GB-sam8si!XjDbghIih4>XWp5<`O(IMjRW=oC{j(YFKRHY@OffD47ve8%*uNI%~NG;)xYV=lMRi*Hk*XL}8Hx3i}_ZH}DFFKFrpat1riqx91YLG5o6_^~4yljCI}0c5{KQ}&r2H6<W}1)xyjfflaDWImccx|qUUai%r$$Jk>m6_iIR_{a#Ck}dlBCxBMzQ7J8ZC+D8VdVF1YuOz_Ch-M{X$*jkh3|`7r436D2wRA0FB=Gw%i5NPTuTzJU(%#or))icdtn*aCgh+-Y@Yp!Ev5}XhQl#HAYE%pzS3Dgexw}WVQACFrQsX!ah0+(f#R}GEa3G`;AT3r#7>NQj09zwzJ*wQbS##;4^=Bn+9^=Mw3Ja+}q!*jEf(1(<0RRR>=`}v%YGB7O4=TVH(;=HFXY8_fm_h}*`lLh4?heJD_cqib-YBywS=@|^mQZiIRx|-kj<iKc3>-k14HSeHkJuL@+@8*yQGSu%q36-^_JUd5a?Z}Mt1FwnOqVJkjU^^W2Jk`#>Jx$1<ZdYH38oXy79;v9_rqi=C516XhLFn?@{2sou2jykCAK~*oIG|MEBNHR{IsZ)T!dHAX}T<staM{~(&9p)K4c>A;N_XR^*>UXyU^Ja9`aTNVt3zud$d(CJ@<uNXu@?Nw;)&BVcE4Yt8;Q>rn%(UUEa3j_;LZeaRPLZ1oR@BmUax4Npv-iI1`kK6+4;Vs_Igw1eL*3rNMRC3Q}+?I@3`@gQ9rhAe><{*_Dl>WQHp7M3u9B#XEVR*3>h2oF86w%y7BX{S!7JLkSD&i!3iPlbl(`enm8oT-j=D09J}q6w+o{!FXiT#aH-b@ttcs#HBnQ3s8P?UiyRYGB1U#niYBTH2@qM0VsL)Hd(YJRSgvoi<88lp+Qe8W9&P$z$v78J3L-3iKveAMX)+~WZV9EFINR@d9%VRULTFbm3Z9yqADltt?~Y`6oDFc3Ej*L7?5IYy*xx)w`M#%ZYgqc^oSy(iwD!kod8ThHWyv03uj@KVF+kFiQ}e)&eMZeu>oYnhG25s6dWoW+?nQ}fAqVb%%TH!xF4LXIb^V2GBX%L1YAjN2I1H*-Hse`kr63<?)xg#P@|!;`;EE0u>TiF!+`)wm!p+??13jDfviD$<Fc!qUSJ0e3k@vrgFpxY+%bicJ4D-$z`xg9%f)0`3`|xSbR@Vh{&DV$VLS9eKwx#NGb*|YLEV#V9F`1>%NOrRo<a$CVd?7)pPK4z?M*NRW)G`LrBRMHBcFx%z}O4YgupO#+z7N#g^NTgP2AgToh@L}?qx1LHe#)?wxg=hG;(<;6R%zS>;cP+RYmB*7BFzgwkfq&hNbBbg6RWudn<Y{<}|LL$-dRGXCiH)(~+~>is3S2e=`;!x#es&+{G)SLlw-%<?T3B<ub|_+g_CMVscRQ304o%NbRvdx2051h8>^{ajP9gl#oUc!SHnJG=|aryuqXZt0+m4mj@QS*iOHgPyo-fqCmNCBz6%W6qG=Rv`Ygymj@uHx>MUc({LllE2wK#A%Uc*;cf;wWHHjmVyP4bPLQet@}jVgDe%UyikMn4re;`a6*o?;Qc}`ubPW$Jim&k4?Yw#kj*{J48d5Ym)S;3wt;e`a4Vi$O#F_6jjzvk}k;cB4mP}qqAdIECI^yR&pKofJye>hD;7032ul>NB1je{-9rT>C&skVTS4LezMgY3VECtlMzjIKnChFKodWgpYgkB8H(T~JjCuq#3R{V|Cs+oFbE5P-r3cpDkriR+Uqpq_1N)Cjzr0~JWjynphGub#+Te`c@l|EU<e=##|L;|xjmb5ml8_Xyv4kx>^r@FxE-BU=5E)#N;F45@JLclj==7q$NhNU^)E_lHlZ<?$dqZJjpr--F+#c-P7UW!Rn6qX6<l)@TRBtKfns<yL#_qlimfdyhQs1!TqO2jGJW(YP<?{kO{7^;F8P-0PH6A-&z_lwQM5ssC(NIf_yI;+YA0vyBSki=g~a?QD}<kP6ADN8~r5I}xc2qSJH;HAev1gcYRW<&V(^32f4!B(C{L$PYsvyf&MQj>MrOVkrKS=6{7Y*36Mgiqa8F(n+TKui+Fb(2I603=lU@>gJ7MH0kI1*@quW2(wIU^gec@JL~bLKU^FNFFW~e<6F@WQH~*__<M6ET+b(A%zL2wL4}@O3K7>R;f$)bCBOc#Mqj=XBrP@@KnK^-<LJpB-F_W+!R#@Sc5#$6p5?FccEKS4r!9x&(M3Rt+OtPtL?O--qQz3lm3=fpTI3++kpkO&USKo*K6LyN+vqrcJ{N8up>}lH*=&ZY`|_6Q3DCc*GFK2Ecxwc!;`&D&^i}&)v2!lOx+bd+sKN#3d?5(-%&$h$gYI6$22A?Q7O{Ftj>F_<5dk;O!CQcY$Mw_#y?P^k(_(LT0&z`INfVftT~eh*0!+0nk%Cd;*=jcE<Do14o*K8FrG}rrBC`~i@~8!2C;9Jrl+J@<cE*&QhrxZNY<J#2pbUX;NcEwlWh_bOQ5W5o0(YAbTo8KETt<bsn|jXVj@$3=a?=c(j-Jv<%qwQvZUhJ+WG~w*z+7saAkU%fk)<9&CZBox!vN5g1($x{a|hohUI)q*^jhOO;r#^RFVEAxY25{=B8#K*hKne1yh@#)*uC~m3YPy5;Jq8Wm(aDK1V=OY{QHhVHI4Ko6=41%V<F5axPwNMBGFomOO`GF9inJ0az)qN$d>nOWl<;5_d+GB(ejW;>rc|o4_6gdUqBEsMfC>ZK|D+$q>Tl=_J%R62q+>T-0?<6^0emV)Ry;2_@oOUZE3kyCK}p^i!RTC!P=pWxD0kl(1Z%=EZh7Pz5wfZL*ZcSt1uXHU%Wex$hjydzBKcxQs8!o{@yJ$S;8@20>2WAmTISR91D;6gO!D#=)U;aDwX>#|dcVLg=2}@>CaAkCJMRuH7HX4ET`wk|8{^Bv!E+i^)Gh7;2*K0vy=XpWilBU^Y4q1NqKIraIL`qS5R|<txRFhCyh_g#}#GofLtE_Hm*eCZa=}|H`lcA&q@X2=1H8nH+a6IJrq}zm5;zgc4ZscRuc-a%&RaTf`3#G$X0xMrrx`c?2?x4p4;%pv%o@4t480VjF@7PTamdmvXV0T5TA^hG6}CZ|TbRN`26PY$-HL)&~sME>mQNrQx%z1$rlu3JX^F_^y)Dn=KupZST8h+1@p16_&t3#?_H(6h<y1Ww}64sg%xV@hg>XjdG-Y|C3#W1*O#?=B(=zB^Z$DnqGm}tX@T+TARln5`+mV8J*EudPfY@8LX!Xr!q!FTCc?0sbtudO7-#`>`jWHrNM(&MjVcT+_}Q;VoS%*0IE|+@SPe*%wi38-3v1(r~rU3h3b4!kl?t^D2F9-+}6Kck`OPN!Zk7sN<~%a<SSb9dRE!ncxchfhaQ(bHz>LjBL6)X8xb7uQma%A7Lq$GPD4{Ks)p-SluMej0-oP%3Cx}d{VUHr6kdEKqaRKLt12<8Y=HYV>f<2ms~^=N+YJRo1AD1>uWOk<wnA<eQfB8~f_2j~zJSF!khY2=<<o&FI1hp;H|Wq&r$Q0{*OC*7oU!|*R)3ulLhH0tXi*E+)nHo}Bg>%x0=nAIl7Z^r@vACCQu<wy`;75oehC2UfyAku6RH^e_qd#VX%W}1b4y8PcwT3(a`5kq6{3ti8<%}gS(za(L<YB`CO&mqUVmPsP_oNiV}M}L1zl7bNF==6>LSlM5t#S>Yrk}Y$!$9?NGR3En^o+y0SV<eC38iOs&z3)Q~U&9OZ^B@4;L`>;61GZGE7@~&zy`}qS_P&IiN2{$tAO#1Vt=4A~Jm#nrkyx$Yr#}HZM-esTS0+NFW=T?qJeJVk+-|s+5;xDiCY9QiWZr*v)_u$u<Stg5DU^ej|il@&rS`3RTbKZA!JM%v>5%>j(X!c1!gb<P5psnby7~2ROK8RskK?85fB(C_7@gcnF&k#R6y?Yo2cN8-(zCJL&yd9t8}eGjWtW09k5}mrABqd5+o{mE#ItSzO>uER{(UE(VsAc7-n_#N+3t&P_SBiF*${Y*S$qPBPhDKuGQ@$~S~pAc%O7ahyfI3n*@0#HYZlU?L@HBT>*i<1J`2_H%_d@5v5XiuWBO3L+!&Qj*okwC24W#?68vC3FTjcaIEwC&rCc%Vk0cHGe7jTh7qQanBC5nRy}64hL~rauzXZ{HCy(RANJE%z0r-udq(9R*o$)?~zGYW<c6Hw6RhLT@0FwToZZjNR`a3o-=Z*ZhrHUIZ6-KRZ`t1&N;U{zM>CzqGt?`SeaL*QM7?wg`A1v;PezmVZ1voSw-%Z5g14Qw2^~UQn}|<Rg^{GsaPf?r-g_sBq9Y&DnMWLs5L5rQ>@ascZb+kJe1|NiRqZEBN?luSxyB|f*HYr?`7JYhHEHl8K_HFO^)cfo7CMdn}kfixOYz9Dp0^EoSHMwoq(v}3_1k{)r|R0KiEw*JwDx^jtNgwUsSrltfTIAC8dXvY1Cv<*#@s-sNV0FL5n085?T=IH5t%Z4}GrP3kRx-q^q5W<F|<)%rXabRsomvS=FvvnaILRRmIH}{a3T@s}Q`eP3p8;HwEd4dO*IMK1Ce)WR>exnx}QtOQxu#FH*TA65-;{Z)oT?0coQp$nWC{x05RPlX5buOguZ%4PU*G=}ixL)bO5JXOaOK1;i=hIIDsWD$;!V7jIB=Az14_ih!6}t=?GKNEb=qRf+hlcZa2NUxKp~rKYBb>@DyPWObORmlwPtR3+*9V?^>oN=jHLtZ4FhEQ;{dI2=oqZ%%`&nMOP-3<%DK5%Q&h)_~ECzrxCzaQ%Ch1D`3`>~pe+5K&Ik=hbOtO#E%7Yj_%^t{5;a4O~qMMpbnL^Lh<g7ktGSMs%%{<GF#3oNa8~m2_i(LYg7U-bS@caSgNfE3b@Vv+Gy=;5HG{9?#bFf78%f{J@-f)sN$kJXBI)cbUvBa!tqw`S3b`#5_QjE4X(P-um%6npwLvx>0LdrrrY7Y5l79=tQkgC?zfDmEUW}UA!5}C-{t5@Xm<Sa4;f~>#8g;vF4C--xQqHf=qTzScQA2(8u%hpB~A9p8`zBKa`{zUQJT%DhP#C=UVk~Q&i&{^JMQ_0UN<VXH(WG%}48FjaOTeM}(KGHTun}Q`;_gZaxIf3dEuVFk4^T2Dzkf2rlPs@ob^OPb$qDEYJ#SUFiR$W|MEaU^?gcB<fToNy+&Q%d&co(7T(5_waU{B;nPnW@Ui2om1kRO3L~|m|h8L1&adws1R~<is&{-Z_9i#;}zHR=yiVb_1rSR-=Y+EK-qd|<gk&~bxz$nhY3WTE(lAq!uQ#N>N4uqXdL*|uM2|I0`wvVPF_E2-J#&ET|6RY%0S)}V<YnjLpCHeb;V)d+9)Nc*hPx_7R2{}*vpPpe7l_`k%g~>Gc8Zm2jCOe04Ig#pbCoi>wbf1i4H6+ioj%?KcNZgrxb5T{VZ=jHk*x#MOPJKF99QEMn2#s()p1KvWS+;tbk+>9_`6OOv46fl~ZoSm7Bc^gqML~=qL9Sxm=~5PtB~Gwlhf6Rav&1mr6TtMkx=2Y&TX!tnS)zDLHln)FvgO|4~2-m>JG(J%7zzgNpK%*(!qV0g@SRLGJMY|87j}VzYZ~$LhFJhKRPQ%A){P8{CQ9HI21?v$KOU2k$>O^5B`9jjNT#@5Qx#?)zM@8elT7OR1C;kzvOU=qKo31uot64<ZUjX!;-pD>QqOZ$xg8Ef7(WIqOU|qDA4qwVi{jUN8lf(5{}Kk-bi<F)X(51l|c1sFIwx*ipj|VhJb%U2xFfjgM~*n&eh-K=+r2U9zwHNd*qLa`i{RIU{UMLFy?-(MbNB&z8(F9S|F`5mhB-YKfO^Q&4A}4SXM{bgBnlGmNy%xg-^YS;{I+;)O%lz%l7Mr3}O|H4Ty^1pb;5KV%Q)qL??OS+j`(fNMtUo`PbTlUA0Ks)0xoV_B9&l0Xl@bxDXiwB<nVntIkbZ$~rs97g4)Uw%F&{2%~t#BX(3c@5OKSDUS)jn$+FO*fbUJg$IKUCH9Y270Lm1*f=9j`~Vo6LdGwnL&_4VC6>t8GOkAr|##Hv6!BJE9-3E0io7__cQe^Hl;O%?ul?EHmvnL#k0QonHU=^>>(~XvtC0z&$wGV3RTy!k00SDcA^PMe*ggF1p-(J4B@C6r(1J&C@M><8)p)rIhr6kY2pZLox~h1DTV4NJqKn{5{6hwq}Ie_40Sz`(E|FgL=0ekRW-Y~|H*3<?O5%jf_y6w(qU*N$2m=`sT=PrWq$j}iuyeW{dt+wR#qc9JDrqh_V?h_nw3GlG%TgVTRCnOk~_VkXKlvavYEer<v;+SK*wC-EFM6Us?IYYc;p;MF7|6k;P$YtQ>$#?hZJ7p^&%m?uFvG-LV%PGTQ7>pG9-BITrSYo!K3^duPniG1$4Ful}KcN-z=_O7V(+*lf+XGcu7Y)$}nShZVD7FKDh4@<;K;HmeH6kRe48t)F4l1T!O-=cBbs8!?XReMQ))fq%+?u3&FBOb|0*=RxAU^t?LI!aplb^d}>c*nAO|R6^b-XrnhYYJ20O2SXwlEji~a}t!*v)TuH`{o3ga0E1v(QxU<-?L8?qvWA%zT`he<90c-&>V{9`H`~xpZ$SYK8Vt15LL$m7ZpLS;Iu9Rx%<tt0bmnIPM@S9K@=~Zbl6RfFcoCbquBBhjn%L`_L6mS$-XrYEtsYw8Yfcs`%xmMUO3CF}{p0h$`s^FO`#SW-u$sird6yq7nl7BS)ypA_#Jk#sDRP#A1_O{Qby`ldD>`Ra^8W<BMmCgik?(bhmg6;iKH|%`1TwTo(FYz*lwb&erX&UNy35M~dPhm30KV<!%LK3%?s*%4-(MZC8NP(7H?`t<+N)vz#uTv6SOzK{vxw)A)7E?{i*jK0p!uYsx3`=M6g~}<DU~w_=oIS=wt^(eZQ;ll@CKAMgj?_1w-o1bO^P9)xoyn?COz(f@hlg94jFU|u*f+RP=&L5{{J0I!33aW_5Nc8Y!<6_`G;gG)RgNvOe2y`v24Iqt-}TE*axo5iyA=$+xPoWpHmThv7B;Q=Nw){=!D*RZmGKP$=+Pv8nu5S?tF*ae4D+tFV35@t-SX3$Mz=wP+i3GQI(A!0+TI&}6}W1|8Yx7^J-E0pKS>93Vj7-7$E&Magq&vo;NV4}hzUP>IDBfGzA;{^mXTkRQz_2or)0e!j16Pd8opj<PB}>qsv+8TSNNJ^ENGe_NE~!>{?wZfEOa)m9Gim>19;rLwX|}@sqW@0Ovb_{lLoq7wom03TZ#b77-1k^dx!k=ROC20NL=c~Iyuza3zrvsj#GIMfI7Ys>^;y+(+()D;-K}EWHr!q04O*)NH{_w`SHW(50g<TZ{9KTbvNz#{rzoKQ1jH33%nboRpN*9m*J!4_=d9AXu`=+CKYqo;BQ|Z;o4g%*1LkK>gao&ZR_oHDDSW=VK?8fsAEVK0=QC<r-+t2f*ReruFM@XR$QaTl0&To!aQrl4T2DvehcAKblNfl2HeV~e)e^d!iBwpJ@JlgN{_CUOqn01=CfiVaQZ@R{n3CQoIhqIrC;i=KRvV7DqC@JId;+5G62ACvF%cB(t$sn=m2&)aNF~dY;h6T`4m@M0I^vHV6vzVr%QTU^G(F6C6&=+XicA^*V=I;<(C<v&$iupp@M?amHNv0noj(RFg3>p`20xh4k479a(@r+rOW6BXxlLfYATxxhpU!j!^VP23Pg9LP-ZT1Bgekf$H(s<K0Z>v;{I+F+1$N<{K4`~V1)jN#0jUT<h0Y!F4D|o<2!YD=lki#2u}y@4=}{6qR&6Z_v)%h)sM%zymO}kr&EIngh7Vfh?@M-h8#E#QSKRluk`_*fL#CYMtU4&J^V3}wqVy8ctnbxGc0oafr)uJ<NrIHIlURki=vYAfNY1}$Ra8fs)2R3C_n!%D)Rxi'
)).decode("utf-8"))

_SELLABLE = ("STRAWBERRY", "MELON", "MILK", "WOOL", "EGG", "TOMATO", "CARROT", "WHEAT", "FERTILIZER")

# Steps of `_TRACE` lookahead used to predict a glut. Stays at 1. Raising it to 3
# measured +3,812 against `route_variant.py` sharing this file's own route -- and
# that is a mirror, where `_TRACE` lookahead predicts the opponent exactly because
# the opponent IS this trace. Re-measured against three independent screened routes
# the same change is worth +59, -421 and +2 with identical win rates. A fresh seed
# band does not fix a structurally wrong opponent; see README.md, "What _front_run
# is actually worth".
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
    'c-rmU-EPw`6bJBk*|jfhAAfQ;P#F^)l}e=v5Kn@5ca9Ucb=$;s{K2}-^8a^%ga+!;<oMX}pS$NTtNY#EhhHES0gf2F0jx1Pjp__4LNvl(1#aP$V{IARm}*Pwwv=g0+D7PdU~U9ohRc`1OafH^>cD42Tl9cg`9h#E8fRD<4HMWryhoIQk@SQr10L5I#0a0u*Vr*EDTd}m3m;{Pa=*oBbP&AU;22HtRzN7BzscRF`|Wn)YGJ%2dU|?#dU|@^WQ-(+`(Uwl7A(IK10prt9>X{R9Ao9N+dSRxHduL3(nlYC^wGyn4!l`^-)--oKd!dhA9%y&0`KNs*LB@H!^(g@!~VmvhaJ%t@aIz)6t(MdW;P9uw4SHz0uZ#>@y`<f9m(Q^ybgb#lQ_FXO(xfl$N#rmx{0usSQ7-Nz7P#1+Fpwu`tKJrXQhZV3BkW6hXBD(bRv`pGep-6cZ<SRgR^>iCG|_tr`3A%4XaQ0`S<j^kKnyUxQ#*XOUKL*KAS#Q?W2!d>YJ<{9^50#ke;5Np2g9XBCEyiJ}Qi?8dfKMa#kEahbxb&6EKy+mxrFmEd<LNfqgk#9(4l=s(3Lw_+hYcV*I%NI;_e7>AEi9y36ko=hOC`@C$G|vNrS!k5w^l(8t@Xu^Ci^`<XP27NcQPye!10N##Kz+LmDXKwigH0w}<jVPYX(hRUl>mQ5y8vj0#W_aFMO8VTQ$&{LgMmNYAomPnBkSFX$2!Gc*1yC~rzOUmh!H$fsPC|~!b=<{Z?#!{3i_a0E!RhF_)eX?k6-!ax*lnC(ph3_RsvD<=WdOG&%xD6+oSRgnBh(+ZFDwRqLqoGE_cMPi>x2XoE!iTLdONuSm-_%P2OTr1TW5QQr7Kc}edmorBi%A}*Ez5mn_<6P6J+2>ruC~LuJNP-g7&;QBkgfn4q9d>~OaUDM9?!()aT8Dx_=U!2AaM76vzg2UcUF`P&RpVWXgX>qgy$g12=LepH#0Pz_LPT{LMsBXvwZlele283$K$fku@P;#oslgKtytRDT${I)dqCi|Gt%uClR>4^vaQ*6E0mGigSPNGWkR%p*XMub&ODh!v*2ygg$2D!n;TjozJsZQsD%*(uPw!gE~naWN6%_^j{DUo7x+`+OW8w%GCPMuZQQ1RVuJ<p_;5Ap-+!s{)VK'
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
# Route-specific: swept on each field plan, because the glut term it scales reads
# _SUPPLY, which is calibrated to one route. On this plan the curve is flat from 1.0
# to 2.0 (+33, +32, +38 over 40 paired seeds, every CI overlapping), so this takes
# the middle of the plateau rather than the argmax of a flat measurement. Worth about
# +32; the route swap it rides on is worth 153,000, so do not spend effort here.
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
