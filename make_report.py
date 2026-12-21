"""Render the assignment report from the saved model outputs (original dataset)."""
import argparse
from pathlib import Path
import pandas as pd
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit

def build_report(results, output):
    """Render the seven-page PDF from the saved result tables.

    results is the directory of CSV outputs; output is the destination PDF.
    The written discussion applies to the original 582-student cohort.
    """
    r = Path(results)
    prof=pd.read_csv(r/'profiles.csv').set_index(['view','group'])
    m=pd.read_csv(r/'models.csv');st=pd.read_csv(r/'stability.csv').set_index('view')
    over=pd.read_csv(r/'overlap.csv');assign=pd.read_csv(r/'assignments.csv')
    assert len(assign)==582, 'This narrative interprets the original survey only.'
    W,H=A4;L=44;R=W-44;span=R-L
    c=canvas.Canvas(str(output),pagesize=A4,invariant=1)
    c.setTitle('Student diet profiles');c.setAuthor('Machine Learning course project')
    ink='#202124'; teal='#32536B'; mute='#474747'; rule='#D4D4D4'; bg='#F1F1F1'; gold='#727272'
    def txt(x,y,s,size=10,font='Helvetica',color=ink,align='left'):
        c.setFillColor(HexColor(color));c.setFont(font,size)
        getattr(c,{'left':'drawString','right':'drawRightString','center':'drawCentredString'}[align])(x,H-y,str(s))
    def line(x,y,x2,y2,color=rule,width=.6):
        c.setStrokeColor(HexColor(color));c.setLineWidth(width);c.line(x,H-y,x2,H-y2)
    def rect(x,y,w,h,color):
        c.setFillColor(HexColor(color));c.rect(x,H-y-h,w,h,stroke=0,fill=1)
    def para(s,y,x=L,w=span,size=11,lead=16,color=ink,font='Times-Roman'):
        for row in simpleSplit(s,font,size,w):
            txt(x,y,row,size,font,color);y+=lead
        return y
    def head(n, title, deck):
        if n == 1:
            txt(L, 42, 'Machine Learning | Project 2 | Lodz University of Technology',
                9, 'Helvetica', mute)
            txt(L, 78, 'Student diet profiles', 28, 'Times-Bold')
            txt(L, 103, 'Food intake, cooking conditions and purchasing priorities',
                12, 'Times-Italic', mute)
            return para(deck, 133, size=11.5, lead=15, color=ink,
                        font='Times-Roman') + 18
        txt(L, 47, 'Student diet profiles', 9, 'Helvetica', mute)
        txt(L, 84, f'{n}. {title}', 23, 'Times-Bold')
        return para(deck, 110, size=11.5, lead=15, color=ink,
                    font='Times-Roman') + 18

    def foot(n):
        line(L, 797, R, 797)
        txt(L, 813, 'Machine Learning | Project 2', 8, 'Helvetica', mute)
        txt(R, 813, n, 8, 'Helvetica', mute, 'right')
        c.showPage()

    def sect(s, y):
        txt(L, y, s, 14, 'Times-Bold')
        return y + 22

    def tab(y, heads, widths, rows):
        assert abs(sum(widths) - span) < 1
        xs = [L]
        for width in widths:
            xs.append(xs[-1] + width)
        line(L, y, R, y, mute, .65)
        for i, label in enumerate(heads):
            x = xs[i] + 6 if i == 0 else xs[i + 1] - 6
            txt(x, y + 15, label, 9, 'Helvetica-Bold', ink,
                'left' if i == 0 else 'right')
        y += 21
        line(L, y, R, y, mute, .5)
        for row in rows:
            for i, value in enumerate(row):
                x = xs[i] + 6 if i == 0 else xs[i + 1] - 6
                txt(x, y + 15, value, 10, 'Helvetica', ink,
                    'left' if i == 0 else 'right')
            y += 22
        line(L, y, R, y, mute, .5)
        return y + 17

    def note(s,y):return para(s,y,size=9.4,lead=14,color=mute)
    def by(view,keys):
        p=prof.loc[view];return [[label,*[format(v,fmt) for v in p[key]]] for key,label,fmt in keys]
    def t3(y,h,rows):return tab(y,h,[span-246,82,82,82],rows)
    def t2(y,h,rows):return tab(y,h,[span-210,105,105],rows)

    y=head(1,'What is on the plate?','In this survey of 582 students, estimated emissions per 2,000 kcal were 32% lower in the plant-rich group than in the mixed group. The two purchasing profiles showed no clear difference overall.')
    y=sect('Three food profiles',y)
    p=prof.loc['Food']
    for key,label,body in [(1,'F1   Low produce and pulses','This group averaged 82 g of vegetables and 2 g of pulses per 2,000 kcal. It had the lowest mean nutritional adequacy score and the highest proportion living alone (62%).'),(2,'F2   Mixed, with meat and fish','Vegetable intake was nearly three times that of F1, alongside the highest meat, fish and ready-meal intakes. Nutrient adequacy was higher than in F1, but emissions intensity was also the highest of the three.'),(3,'F3   Plant-rich, low meat','This group averaged 340 g of vegetables, 67 g of pulses and 4 g of the selected meats. Its sweet-food intake was similar to F1. The profile does not establish that individuals followed a vegetarian diet.')]:
        txt(L,y,label,12,'Times-Bold',ink);txt(R,y,f'{int(p.loc[key,"n"])} students   /   {100*p.loc[key,"n"]/len(assign):.1f}%',10,'Helvetica',mute,'right');y=para(body,y+17,size=10.6,lead=15)+11
    y=sect('Food intake and dietary outcomes',y+1)
    y=t3(y-8,['Group means','F1','F2','F3'],by('Food',[(k,l,f) for k,l,f in [('Vegetables','Vegetables',' .0f'),('Fruit','Fruit','.0f'),('Pulses','Pulses','.0f'),('Meat','Red meat, pork, processed meat/offal','.0f'),('Fish','Fish and seafood','.0f'),('Ready meals','Ready-to-eat meals','.0f'),('Sweet foods','Sweet products','.0f'),('PANDiet','PANDiet adequacy score','.1f'),('sPNNS (XLSX)','sPNNS-GS2 guideline score','.2f'),('GHGE intensity','Emissions, kg CO2e / 2,000 kcal','.2f')]]))
    y=note('Food quantities are grams per 2,000 kcal. The final three rows were excluded from clustering. Higher PANDiet and sPNNS-GS2 indicate greater adequacy and closer adherence to dietary recommendations, respectively.',y)
    y=sect('Emissions vary within each profile',y+10)
    bound=pd.read_csv(r/'food_boundaries.csv').set_index('Food')
    txt(R,y-22,'Median and middle 50% in kg CO2e / 2,000 kcal',8.5,'Helvetica',mute,'right')
    for i in [1,2,3]:
        row=bound.loc[i];txt(L,y+1,f'F{i}',9,'Helvetica-Bold')
        px=lambda v:L+35+(v-3)*73
        line(px(3),y-2,px(7),y-2)
        line(px(row.q25),y-2,px(row.q75),y-2,teal,5)
        line(px(row['median']),y-7,px(row['median']),y+3,ink,2)
        txt(R,y+1,f"{row['median']:.2f}   ({row.q25:.2f} to {row.q75:.2f})",9,'Helvetica',ink,'right');y+=15
    for v in range(3,8):txt(px(v),y,str(v),8,'Helvetica',mute,'center')
    assert y<798,y
    foot(1)
    y=head(2,'Cooking and purchasing','Two further partitions ask what students can do in the kitchen and what they consider when choosing food. Each uses a different set of survey responses.')
    y=sect('Cooking conditions',y)
    y=t2(y-8,['Group means','K1  Lower','K2  Higher'],by('Kitchen',[('n','Students','.0f'),('Skills','Self-rated cooking skills (1-7)','.2f'),('Equipment','Equipment available (0-24)','.1f'),('Cooking rating','Perception of cooking (0-10)','.2f'),('Living alone (%)','Living alone, %','.1f'),('PANDiet','PANDiet adequacy score','.1f')]))
    y=para('K1 combines fewer utensils, lower self-rated skills and a lower rating for cooking. About two-thirds live alone, compared with half of K2. Yet mean PANDiet differs by only 0.6 points. Living arrangement and adequacy were both excluded from this model.',y+1,size=10.8)+15
    y=sect('Purchasing priorities and reported habits',y)
    y=t2(y-8,['Group means','P1  Lower uptake','P2  Higher uptake'],by('Purchasing',[('n','Students','.0f'),('Ethics','Ethical concern (1-4)','.2f'),('Natural content','Natural content motive (1-4)','.2f'),('Price','Price motive (1-4)','.2f'),('Organic','Organic food frequency (0-2)','.2f'),('Local','Local food frequency (0-2)','.2f'),('Environment knowledge','Environmental knowledge (0-16)','.2f'),('GHGE intensity','Emissions, kg CO2e / 2,000 kcal','.2f')]))
    y=para('P2 places greater weight on ethics and natural content and reports eating organic and local foods more often. Price matters to both groups, with means just above 3 on a four-point scale. P2 scores 0.82 points higher on environmental knowledge, yet its estimated emissions intensity is only 0.09 kg lower. Neither outcome was used to form these groups.',y+1,size=10.8)
    assert y<793,y
    foot(2)
    y=head(3,'Overlap between profiles','Of the 72 plant-rich students, 57 (79%) had higher cooking scores. Look the other way and only 57 of the 373 students with higher cooking scores (15%) were in the plant-rich group.')
    y=sect('How often each food group falls in K2 or P2',y)
    txt(L,y,'Share of each food group (%)',9,'Helvetica',mute);y+=18
    for i in [1,2,3]:
        part=assign[assign.Food==i];txt(L,y+16,f'F{i}   (n = {len(part)})',10,'Helvetica-Bold')
        for j,(col,color) in enumerate([('Kitchen',teal),('Purchasing',gold)]):
            frac=(part[col]==2).mean();xx=L+94;w=305;yy=y+j*15
            rect(xx,yy,w,9,bg);rect(xx,yy,w*frac,9,color);txt(xx+w+7,yy+9,f'{100*frac:.0f}%',9,'Helvetica-Bold',color)
        y+=42
    rect(L+94,y-1,10,8,teal);txt(L+109,y+6,'K2  Higher cooking scores',9)
    rect(L+266,y-1,10,8,gold);txt(L+281,y+6,'P2  Higher organic/local uptake',9)
    y+=39
    y=sect('Direct comparison of assignments',y)
    rows=[]
    for i in [1,2,3]:
        d=assign[assign.Food==i]
        rows.append([f'F{i}   {["Low produce","Mixed","Plant-rich"][i-1]}',*[str(sum(d[col]==j)) for col,j in [('Kitchen',1),('Kitchen',2),('Purchasing',1),('Purchasing',2)]]])
    y=tab(y-8,['Students','K1','K2','P1','P2'],[span-268,67,67,67,67],rows)
    y=note('K1 + K2 and P1 + P2 each equal the size of the food group. Within K1, 60 of 209 students fall in P2. Within K2, 194 of 373 do.',y)
    y=para('Adjusted Rand index (ARI) measures agreement between pairs of assignments after allowing for chance. It is 1 for identical partitions and around 0 for chance-level agreement. Food versus kitchen gives 0.016, food versus purchasing 0.020, and kitchen versus purchasing 0.029. The overlap is weak even where the percentages show a gradient.',y+10,size=10.8)+15
    y=sect('Possible follow-up studies',y)
    y=para('Pilot a low-cost pulse dish alongside a familiar ready-to-eat option. F1 has the lowest pulse intake, while price matters in both purchasing groups. Track uptake, repeat selection and food waste. A separate equipment-loan or short cooking session could target students who report practical barriers. Measure participation and changes in eating habits before expanding either pilot.',y,size=10.8)
    y=note('The survey is observational and self-reported. These are hypotheses for a pilot. The partitions cannot show that changing skills or purchasing motives will change a student\'s diet.',y+7)
    assert y<796,y
    foot(3)
    y=head(4,'Food priorities and emissions','Students who favored organic and local foods had similar estimated dietary emissions to their peers. The direction of this small difference varied across food profiles.')
    contrasts=pd.read_csv(r/'emissions_contrasts.csv')
    y=sect('Differences in mean emissions per 2,000 kcal',y)
    y=note('Each dot gives the first group mean minus the second in kg CO2e. The line shows a 95% bootstrap interval. Values to the left of zero indicate lower emissions for the first group.',y)+12
    xx=L+117
    pos=lambda v:xx+(v+2.25)*78
    for v in [-2,-1,0,1]:
        line(pos(v),y,pos(v),y+142,mute if v==0 else rule,1 if v==0 else .5)
        txt(pos(v),y+155,str(v),8.5,'Helvetica',mute,'center')
    for i,row in contrasts.iterrows():
        yy=y+14+i*28
        color=teal if i==0 else gold
        lab=['F3 minus F2','P2 minus P1','P2 minus P1 in F1','P2 minus P1 in F2','P2 minus P1 in F3'][i]
        txt(L,yy+3,lab,9,'Helvetica-Bold',color)
        line(pos(row.lower),yy,pos(row.upper),yy,color,1.8)
        for lim in [row.lower,row.upper]:line(pos(lim),yy-4,pos(lim),yy+4,color,1)
        c.setFillColor(HexColor(color));c.circle(pos(row.difference),H-yy,3.8,stroke=0,fill=1)
        txt(R,yy+3,f'{row.difference:+.2f}  [{row.lower:+.2f}, {row.upper:+.2f}]',8.7,'Helvetica',ink,'right')
    y=sect('Comparing purchasing profiles within each diet',y+193)
    rows=[]
    for i,row in contrasts.iloc[1:].iterrows():
        rows.append([['All students','F1   Low produce','F2   Mixed','F3   Plant-rich'][i-1],
                     str(row.n_second),f'{row.mean_second:.2f}',str(row.n_first),f'{row.mean_first:.2f}'])
    y=tab(y-8,['Food profile','P1 students','P1 mean','P2 students','P2 mean'],[span-322,85,76,85,76],rows)
    y=para('Within F1, the higher-uptake group (P2) averaged 0.32 kg more CO2e per 2,000 kcal. In F2 and F3 it averaged 0.30 and 0.20 kg less. All three intervals include zero, so the data leave the direction uncertain. The contrast between F3 and F2 is much larger and its interval stays below zero.',y+3,size=10.6,lead=15)+14
    y=sect('Scope of the emissions comparison',y)
    y=para('A canteen evaluating a menu change should measure the foods served and their estimated emissions directly. A survey of organic and local preferences alone would miss large differences in what students eat. The questionnaire estimates emissions from food quantities and item factors, so it cannot isolate the effect of sourcing.',y,size=10.6,lead=15)+8
    y=note('For each contrast we resampled students with replacement 5,000 times within each group, keeping group sizes and labels fixed. The endpoints are the 2.5th and 97.5th percentiles. These exploratory intervals omit clustering uncertainty, reporting error and any adjustment for multiple comparisons.',y)
    assert y<798,y
    foot(4)
    y=head(5,'Cluster evaluation','K-means was fitted separately to each standardized feature set. We tested two to six groups and compared each selected solution with a simple median split in the same feature space.')
    y=sect('Silhouette by candidate group count',y)
    views=['Food','Kitchen','Purchasing']; colors=[teal,gold,'#181818'];xx=L+49;yy=y+5;ww=span-88;hh=104
    for v in [.1,.2,.3,.4]:
        sy=yy+hh-(v-.1)/.3*hh;line(xx,sy,xx+ww,sy);txt(xx-8,sy+3,f'{v:.1f}',9,'Helvetica',mute,'right')
    for j,v in enumerate(views):
        data=m[(m['view']==v)&(m.method=='k-means')]
        coords=[(xx+(k-2)*ww/4,yy+hh-(s-.1)/.3*hh) for k,s in zip(data.k,data.silhouette)]
        c.setDash([[], [4, 3], [1, 2]][j])
        for a,b in zip(coords,coords[1:]):line(*a,*b,colors[j],1.4)
        c.setDash()
        for px,py in coords:
            c.setFillColor(HexColor(colors[j]));c.circle(px,H-py,2.7,fill=1,stroke=0)
    for k in range(2,7):txt(xx+(k-2)*ww/4,yy+hh+15,str(k),9,align='center')
    y=yy+hh+35
    for j,v in enumerate(views):
        x=L+64+123*j
        c.setDash([[], [4, 3], [1, 2]][j]);line(x,y-3,x+15,y-3,colors[j],1.4);c.setDash()
        txt(x+20,y,v,9)
    y=para('We selected the highest mean silhouette among solutions with at least 5% of students in every group. A silhouette near 1 indicates well-separated groups, near 0 indicates overlap. Food separation is modest. Its Calinski-Harabasz index favors two groups (119 vs 111), so the three food profiles are a useful description with uncertain boundaries.',y+27,size=10.6,lead=15)+9
    y=sect('Selected solution versus a median split',y)
    rows=[]
    for v in views:
        k=st.loc[v,'k'];sel=m[(m['view']==v)&(m.method=='k-means')&(m.k==k)].iloc[0];base=m[(m['view']==v)&(m.method=='median')].iloc[0]
        rows.append([v,str(int(k)),f'{sel.silhouette:.3f} / {base.silhouette:.3f}',f'{sel.CH:.0f} / {base.CH:.0f}',f'{st.loc[v,"median_ARI"]:.2f}'])
    y=tab(y-8,['View','k','Silhouette (fit / split)','CH (fit / split)','ARI vs split'],[span-353,34,132,104,83],rows)
    y=note('CH measures between-group dispersion relative to within-group dispersion (higher is better within a view). The median baselines split vegetables, cooking skills and ethical concern at 140.48, 4.71 and 2.67, respectively, using exact medians and assigning ties to the lower group. Even with k fixed at 2, food k-means exceeds the food median split in silhouette (0.165 vs 0.105).',y)+11
    y=sect('Agreement after refitting',y)
    rows=[]
    for v in views:
        s=st.loc[v];rows.append([v,f'{s.seed_min:.3f}',f'{s.resample_median:.3f} ({s.resample_q10:.2f}-{s.resample_q90:.2f})',f'{s.unflagged_ARI:.3f}'])
    y=tab(y-8,['ARI by view','Other seeds, min','80% samples, median (P10-P90)','Unflagged'],[span-373,103,191,79],rows)
    y=note('Ten other seeds used 20 starts each. Thirty random 80% subsamples were transformed and refitted separately at the selected k, then compared on shared students. The final column repeats this comparison after excluding all 184 flagged records. Cooking is the most sensitive to which students are included.',y)
    assert y<796,y
    foot(5)
    y=head(6,'Sensitivity of the food profiles','With two clusters, most students in the mixed and plant-rich profiles end up together. A third cluster reveals how their diets differ even when both groups eat plenty of vegetables.')
    alt=pd.read_csv(r/'food_two_vs_three.csv').set_index('Food')
    y=sect('Where the same students go when k changes',y)
    y=tab(y-8,['Three-group solution','Lower vegetable mean','Higher vegetable mean'],[span-275,136,139],
          [[lab,str(alt.loc[i,'Lower vegetable mean']),str(alt.loc[i,'Higher vegetable mean'])] for i,lab in enumerate(['F1   Low produce','F2   Mixed','F3   Plant-rich'],1)])
    y=para('The two columns show assignments from the two-group fit. Its higher-vegetable group contains 274 of 305 mixed-diet students and 64 of 72 plant-rich students. At k = 3 these profiles have similar mean PANDiet scores (59.1 and 60.2) but very different intakes of the selected meats (73 and 4 g per 2,000 kcal).',y+2,size=10.6,lead=15)+15
    y=sect('Sensitivity to omitted features',y)
    y=note('We removed one food feature at a time, refitted three clusters and compared the new assignments with the original ones. A lower ARI means the grouping changed more.',y)+6
    sens=pd.read_csv(r/'feature_sensitivity.csv')
    for idx,row in sens.iterrows():
        txt(L,y+3,'Selected meats' if row.omitted=='Meat' else row.omitted,10)
        rect(L+104,y-5,335,8,bg);rect(L+104,y-5,335*row.ARI,8,teal if idx>0 else gold)
        txt(R,y+3,f'{row.ARI:.3f}',10,'Helvetica-Bold',ink,'right');y+=19
    y=para('Omitting the selected meats changes the partition most. Removing ready meals changes it least. The grouping is more sensitive to the definition of diet than to the choice of random seed. These comparisons describe this model and cannot establish which foods cause a change in emissions.',y+9,size=10.6,lead=15)+14
    y=sect('Separation within each food profile',y)
    y=t3(y-8,['Food profile','F1','F2','F3'],[[label,*[format(v,fmt) for v in bound[col]]] for col,label,fmt in [('mean_silhouette','Mean silhouette','.3f'),('negative','Negative silhouette, students','.0f'),('negative_share','Share of profile','.1%')]])
    y=note('For 40 students, the average distance to members of another group was smaller than the average distance to others in their assigned group. K-means assigns by distance to centers. These two criteria can disagree, especially near a boundary. Use the profiles to plan a pilot and ask students directly about individual needs.',y)
    assert y<798,y
    foot(6)
    y=head(7,'Data and methods','The analysis uses the supplied workbook, behavioural CSV and variable description. The 582 workbook IDs are unique. No source cells in either data table were missing.')
    for title,body in [
    ('Row alignment and units','Both files describe the same students in the same order. Before joining, the script checks 25 identically named fields, including BMI, food intakes and reporting flags, plus daily energy under its two column names. Daily intake measures quantity. Intake per 2,000 kcal is daily intake multiplied by 2,000 and divided by daily energy. This compares food mix at the same energy level. Daily and normalized versions were never entered together.'),
    ('Choosing features','Food uses seven quantities from the food-frequency questionnaire (page 1). Combining red meat, pork, processed meat and offal prevents closely related categories from receiving three separate weights. Poultry is outside this measure. Kitchen uses the three practical cooking measures on page 2. Purchasing uses three motives plus reported organic and local food frequency. These five variables capture stated priorities and habits. The survey does not record spending. IDs, demographics and outcome scores were excluded from all fits.'),
    ('Zeros, outliers and scale','Pulses have a median of 6.9 g per 2,000 kcal, a maximum of 483 and 31% zeros. Vegetable intake ranges from 0 to 1,646 g, with a median of 140. Zeros can represent non-consumption. High values may reflect diet, FFQ error or energy normalization. We kept these observations, applied log(1 + grams) to the seven food features and standardized each feature within its view to mean 0 and population SD 1. Bounded survey scores were standardized without a log transform.'),
    ('Distances and fitting','Euclidean k-means minimizes squared distances to group means. With standardized inputs, a one-SD change has equal weight on each feature. We treated averaged questionnaire scales as approximately interval-scaled. K-means favors compact groups, so gradual changes can appear as boundaries. For each k we kept the converged run with lowest within-group sum of squares from 20 k-means++ starts (seed 41). All profile tables show untransformed arithmetic means.'),
    ('Source discrepancies and limits','The age bands use different boundaries at age 20, and 112 students fall on opposite sides. The XLSX sPNNS-GS2 and CSV score labelled per 2,000 kcal differ for 557 students. Only the explicitly identified workbook version is reported. Median energy intake is 4,901 kcal/day for the 26 records marked under-reporters and 1,140 for the 158 marked over-reporters. We retained the labels as supplied and refitted on the 398 unflagged students. Physical activity is already categorical, so the protocol rule for raw activity minutes cannot be reapplied.'),
    ]:
        y=sect(title,y);y=para(body,y-2,size=10.5,lead=14.5)+12
    y=note('Run the analysis with run.py as described in README.md. The results folder contains assignments, model comparisons, stability tests, cross-tabs, emissions contrasts and the data behind the interactive explorer.',y-1)
    assert y<795,y
    foot(7);c.save()


def main():
    """Read the report CLI options and build the PDF."""
    root = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--results', type=Path, default=root / 'results')
    parser.add_argument('--out', type=Path, default=root / 'docs' / 'Student_diet_profiles.pdf')
    args = parser.parse_args()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    build_report(args.results, args.out)


if __name__ == '__main__':
    main()
