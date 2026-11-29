"""Rebuild the nine-slide live demo deck. Text marked PENDING requires real PG evidence."""
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches,Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE

ROOT=Path(__file__).resolve().parents[1]
prs=Presentation();prs.slide_width=Inches(13.333);prs.slide_height=Inches(7.5)
BG=RGBColor(14,18,27);PANEL=RGBColor(29,38,52);PANEL2=RGBColor(38,50,67)
WHITE=RGBColor(246,248,250);MUTED=RGBColor(166,180,197);LIME=RGBColor(201,246,109);CYAN=RGBColor(113,189,222)


def tb(slide,x,y,w,h,text,size=20,color=WHITE,bold=False,align=None,font='Aptos'):
    shape=slide.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h))
    tf=shape.text_frame;tf.clear();tf.word_wrap=True
    for i,line in enumerate(str(text).split('\n')):
        p=tf.paragraphs[0] if i==0 else tf.add_paragraph()
        p.text=line;p.space_after=Pt(7);p.font.name=font;p.font.size=Pt(size);p.font.bold=bold;p.font.color.rgb=color
        if align is not None:p.alignment=align
    return shape


def rect(slide,x,y,w,h,color,rounded=True):
    shape=slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE,Inches(x),Inches(y),Inches(w),Inches(h))
    shape.fill.solid();shape.fill.fore_color.rgb=color;shape.line.fill.background()
    return shape


def base(section,title,subtitle=''):
    slide=prs.slides.add_slide(prs.slide_layouts[6]); slide.background.fill.solid();slide.background.fill.fore_color.rgb=BG
    rect(slide,.42,.42,.13,.18,LIME)
    tb(slide,.7,.34,8,.35,'LOADOUT LAB   /   CSDS 341',size=11,color=LIME,bold=True)
    tb(slide,.68,.87,12,1,title,size=30,bold=True)
    if subtitle:tb(slide,.69,1.68,12,.7,subtitle,size=14,color=MUTED)
    rect(slide,.7,7.14,11.9,.011,RGBColor(57,68,82),False)
    tb(slide,.72,7.19,7,.2,'FALL 2026  •  DATABASE SYSTEMS FINAL PROJECT',size=8,color=MUTED)
    tb(slide,12.15,7.19,.35,.2,str(len(prs.slides)).zfill(2),size=8,color=LIME)
    return slide


def panel(slide,x,y,w,h,title,body,tag=None):
    rect(slide,x,y,w,h,PANEL)
    if tag:tb(slide,x+.2,y+.17,w-.4,.3,tag,size=9,color=LIME,bold=True)
    tb(slide,x+.22,y+(.55 if tag else .2),w-.44,.5,title,size=17,bold=True)
    tb(slide,x+.22,y+(1.08 if tag else .73),w-.44,h-(1.15 if tag else .82),body,size=12,color=MUTED)

slide=base('01','Build great setups.\nDesign better databases.','A standalone loadout-curation and discovery platform, designed for relational workloads.')
rect(slide,.74,2.62,7.7,3.38,PANEL)
tb(slide,1.06,2.93,6.9,1.8,'PRODUCT COLLECTIONS\nCOMMUNITY DISCOVERY\nQUERY-DRIVEN INSIGHTS',size=22,bold=True)
rect(slide,8.76,2.62,3.6,3.38,RGBColor(47,63,61))
tb(slide,9.2,3.22,2.8,1.65,'7\nRELATIONS',size=33,color=LIME,bold=True,align=PP_ALIGN.CENTER)
tb(slide,.74,6.34,10,.4,'Python REST API    →    PostgreSQL 16    →    Responsive Web Frontend',size=14,color=CYAN)

slide=base('02','Problem and goals','A database-centered solution, not a frontend-only gallery.')
panel(slide,.75,2.4,3.82,3.55,'Create','Build a category-specific kit with multiple products, quantities, notes, budget and private/public visibility.','01  CURATE')
panel(slide,4.75,2.4,3.82,3.55,'Discover','Search public collections by category, popularity, recency, total cost or community ratings.','02  BROWSE')
panel(slide,8.75,2.4,3.82,3.55,'Analyze','Compute joins and totals, aggregate community activity and recommend complementary items.','03  EXPLAIN')

slide=base('03','Seven-table relational design','Normalized entities + explicit many-to-many relations.')
entities=[('USERS',1.0,2.45),('CATEGORIES',4.3,2.45),('PRODUCTS',7.6,2.45),('LOADOUTS',4.3,4.3),('LOADOUT_ITEMS',7.6,4.3),('FAVORITES',1.0,4.3),('REVIEWS',10.1,4.3)]
for name,x,y in entities:
 rect(slide,x,y,2.4,1.03,PANEL2);tb(slide,x+.1,y+.27,2.2,.5,name,size=14,bold=True,align=PP_ALIGN.CENTER)
tb(slide,1.1,5.9,10.9,.6,'Composite keys: loadout_items(loadout_id, product_id) • favorites(user_id, loadout_id)\nCheck constraints, foreign keys, unique review author, cascading dependent rows.',size=13,color=MUTED)

slide=base('04','Ten representative SQL queries','More than simple key lookups: workload drives schema and physical design.')
for i,(title,body) in enumerate([
 ('Q1–Q3','Category browse / price filter / 3-table item-price join'),
 ('Q4–Q5','Favorites ranking / CTE cost aggregates with HAVING'),
 ('Q6–Q8','Product co-occurrence / ratings / NOT EXISTS'),
 ('Q9–Q10','PostgreSQL JSONB / DENSE_RANK by category'),
]):
 x=.74+(i%2)*6.08;y=2.35+(i//2)*1.79
 panel(slide,x,y,5.76,1.55,title,body)

slide=base('05','NL → relational reasoning → SQL','Q1: Show 20 newest public gaming loadouts.')
rect(slide,.74,2.28,11.84,3.74,PANEL)
tb(slide,1.05,2.58,10.8,.6,"σ category_id=1 AND visibility='public'  →  π id,title,created_at  →  τ newest 20",size=16,color=LIME,bold=True)
tb(slide,1.05,3.45,10.9,2.05,"SELECT id, title, created_at\nFROM loadouts\nWHERE category_id = 1 AND visibility = 'public'\nORDER BY created_at DESC LIMIT 20;",size=18,color=WHITE,font='Aptos Mono')

slide=base('06','Workload-driven physical optimization','A partial composite index chosen for recent public category browsing.')
rect(slide,.74,2.3,11.82,1.16,PANEL)
tb(slide,1.07,2.68,10.95,.65,"CREATE INDEX ... ON loadouts(category_id, created_at DESC) WHERE visibility='public';",size=17,color=LIME,bold=True)
panel(slide,.74,3.77,5.75,2.1,'Baseline','Temporarily DROP INDEX inside transaction → EXPLAIN (ANALYZE, BUFFERS) → ROLLBACK')
panel(slide,6.8,3.77,5.75,2.1,'Indexed','Same query + data → EXPLAIN (ANALYZE, BUFFERS) → compare plan, timing, buffers')

slide=base('07','Modern data feature: recommendations','SQL candidate generation using product co-occurrence.')
for i,(heading,desc) in enumerate([
 ('CURRENT KIT','Get product IDs in selected loadout'),
 ('SELF-JOIN','Find products in peer public kits'),
 ('FILTER','Exclude owned IDs; match category'),
 ('RANK','COUNT(DISTINCT peer.loadout_id)')]):
  x=.74+i*3.02
  rect(slide,x,2.68,2.8,2.36,PANEL)
  tb(slide,x+.18,2.96,2.44,.35,str(i+1).zfill(2),size=12,color=LIME,bold=True)
  tb(slide,x+.18,3.38,2.44,.4,heading,size=15,bold=True)
  tb(slide,x+.18,3.92,2.4,.9,desc,size=12,color=MUTED)
tb(slide,.82,5.7,11.6,.5,'Additional modern component: products.specs as flexible PostgreSQL JSONB.',size=16,color=CYAN)

slide=base('08','Live application demonstration','All screens backed by relational queries — no static JSON catalog.')
for i,(heading,desc) in enumerate([
 ('DISCOVER','Filter category → recent/trending → inspect priced items'),
 ('BUILD','Sign in → private draft → select product quantities → publish'),
 ('ENGAGE','Favorite and review a kit; see saved collections'),
 ('INSIGHTS','Live category counts and most-used product rankings')]):
  x=.75+(i%2)*6.08;y=2.42+(i//2)*1.72
  panel(slide,x,y,5.75,1.5,heading,desc)

slide=base('09','Evaluation: what is verified, what remains','Do not confuse local API tests with PostgreSQL optimizer evidence.')
rect(slide,.74,2.35,5.77,3.73,PANEL)
tb(slide,1.03,2.65,5,.45,'COMPLETED LOCALLY',size=13,color=LIME,bold=True)
tb(slide,1.03,3.27,4.97,2.33,'✓ 8 API tests passed\n✓ 420 demo kits seeded\n✓ 2,099 kit-product rows\n✓ Create/edit/delete, auth, analytics\n✓ JavaScript syntax validated',size=17)
rect(slide,6.79,2.35,5.77,3.73,RGBColor(56,51,40))
tb(slide,7.08,2.65,5,.45,'PENDING POSTGRESQL RUN',size=13,color=RGBColor(250,211,112),bold=True)
tb(slide,7.08,3.27,4.97,2.33,'◯ Seed 20,000 public/private kits\n◯ Run actual EXPLAIN ANALYZE\n◯ Record before/after plans & buffers\n◯ Repeat timings and interpret choice',size=16)

slide=base('10','Lessons and next steps','The database is the core of the application.')
panel(slide,.75,2.4,3.82,3.5,'Lessons','Composite keys and BCNF reduce anomalies. Aggregates are calculated, not stored. Physical indexes require measurement.','DESIGN')
panel(slide,4.75,2.4,3.82,3.5,'Tradeoffs','JSONB adds flexibility; direct SQL writers need category checks. Synthetic data simplifies reproducibility but limits realism.','DISCUSS')
panel(slide,8.75,2.4,3.82,3.5,'Finish before demo','Run PostgreSQL benchmark, add actual numbers, validate in a browser and fill in team member contributions.','NEXT')

out=ROOT/'docs'/'DEMO_PRESENTATION.pptx'
prs.save(out)
print(f"Wrote {out} ({len(prs.slides)} slides)")
