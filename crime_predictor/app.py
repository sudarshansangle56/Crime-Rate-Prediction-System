from flask import Flask, render_template, request, jsonify, send_file
import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression
import os, io, base64, json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image as RLImage
from reportlab.lib.units import inch
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['REPORTS_FOLDER'] = 'reports'
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['REPORTS_FOLDER'], exist_ok=True)

df_global = None
DATASET_PATH = os.path.join(app.config['UPLOAD_FOLDER'], 'crime_dataset_india.csv')

def load_df():
    global df_global
    if df_global is None and os.path.exists(DATASET_PATH):
        df_global = load_and_prepare(DATASET_PATH)
    return df_global

def load_and_prepare(path):
    df = pd.read_csv(path, encoding='utf-8-sig')
    df.columns = df.columns.str.strip()
    df['Date of Occurrence'] = pd.to_datetime(df['Date of Occurrence'], dayfirst=True, errors='coerce')
    df['Year'] = df['Date of Occurrence'].dt.year
    df = df.dropna(subset=['City', 'Crime Domain', 'Year'])
    df['Year'] = df['Year'].astype(int)
    return df

def get_risk_level(count, all_counts):
    low = np.percentile(all_counts, 33)
    high = np.percentile(all_counts, 66)
    if count <= low:
        return 'Low', '#22c55e', '🟢'
    elif count <= high:
        return 'Medium', '#f59e0b', '🟡'
    else:
        return 'High', '#ef4444', '🔴'

def fig_to_base64(fig):
    buf = io.BytesIO()
    fig.savefig(buf, format='png', bbox_inches='tight', dpi=120, facecolor='#0f1117')
    buf.seek(0)
    img_b64 = base64.b64encode(buf.read()).decode()
    plt.close(fig)
    return img_b64

# ── Routes ──────────────────────────────────────────────────────────────────

@app.route('/')
def index():
    df = load_df()
    preloaded = df is not None
    return render_template('index.html', preloaded=preloaded)

@app.route('/upload', methods=['POST'])
def upload():
    global df_global
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400
    file = request.files['file']
    if not file.filename.endswith('.csv'):
        return jsonify({'error': 'Only CSV files are supported'}), 400
    path = os.path.join(app.config['UPLOAD_FOLDER'], 'crime_dataset_india.csv')
    file.save(path)
    df_global = load_and_prepare(path)
    preview = df_global.head(8).fillna('').to_dict(orient='records')
    cols = df_global.columns.tolist()
    return jsonify({'success': True, 'columns': cols, 'preview': preview,
                    'rows': len(df_global), 'cols': len(cols)})

@app.route('/dashboard')
def dashboard():
    df = load_df()
    if df is None:
        return jsonify({'error': 'No dataset loaded'}), 400

    city_counts = df['City'].value_counts()
    all_counts = city_counts.values

    top_city = city_counts.idxmax()
    top_city_count = int(city_counts.max())
    risk_label, risk_color, risk_emoji = get_risk_level(top_city_count, all_counts)

    city_risk = {}
    for city, cnt in city_counts.items():
        rl, rc, re = get_risk_level(int(cnt), all_counts)
        city_risk[city] = {'count': int(cnt), 'level': rl, 'color': rc, 'emoji': re}

    common_crime = df['Crime Domain'].value_counts().idxmax()

    # Insights
    year_counts = df.groupby('Year').size()
    years_sorted = sorted(year_counts.index)
    pct_change = None
    if len(years_sorted) >= 2:
        prev = year_counts[years_sorted[-2]]
        last = year_counts[years_sorted[-1]]
        pct_change = round(((last - prev) / prev) * 100, 1)

    insights = []
    insights.append(f"The highest crime rate is observed in <strong>{top_city}</strong> with {top_city_count:,} recorded incidents.")
    insights.append(f"<strong>{common_crime}</strong> is the most prevalent crime category across all cities.")
    if pct_change is not None:
        direction = "increased" if pct_change > 0 else "decreased"
        insights.append(f"Overall crime rate has <strong>{direction} by {abs(pct_change)}%</strong> compared to the previous year.")
    weapon = df['Weapon Used'].value_counts().idxmax() if 'Weapon Used' in df.columns else None
    if weapon:
        insights.append(f"<strong>{weapon}</strong> is the most commonly reported weapon type.")
    closed_pct = round(df['Case Closed'].str.lower().eq('yes').mean() * 100, 1) if 'Case Closed' in df.columns else None
    if closed_pct:
        insights.append(f"<strong>{closed_pct}%</strong> of reported cases have been successfully closed by police.")

    return jsonify({
        'total_records': len(df),
        'num_cities': int(df['City'].nunique()),
        'top_city': top_city,
        'top_city_count': top_city_count,
        'common_crime': common_crime,
        'risk_emoji': risk_emoji,
        'risk_label': risk_label,
        'risk_color': risk_color,
        'city_risk': city_risk,
        'cities': sorted(df['City'].unique().tolist()),
        'years': sorted(df['Year'].unique().tolist()),
        'insights': insights
    })

@app.route('/charts/overview')
def charts_overview():
    df = load_df()
    if df is None:
        return jsonify({'error': 'No dataset'}), 400

    city_counts = df['City'].value_counts().head(15)
    crime_counts = df['Crime Domain'].value_counts()
    year_counts = df.groupby('Year').size()

    DARK_BG = '#0f1117'
    CARD_BG = '#1a1f2e'
    ACCENT = '#6366f1'
    TEXT = '#e2e8f0'
    COLORS = ['#6366f1','#8b5cf6','#ec4899','#f43f5e','#f59e0b','#10b981',
              '#3b82f6','#06b6d4','#84cc16','#fb923c','#a78bfa','#34d399',
              '#f472b6','#fbbf24','#60a5fa']

    # Bar chart
    fig, ax = plt.subplots(figsize=(11, 5))
    fig.patch.set_facecolor(DARK_BG)
    ax.set_facecolor(CARD_BG)
    bars = ax.bar(city_counts.index, city_counts.values, color=COLORS[:len(city_counts)], edgecolor='none', width=0.7)
    ax.set_title('Crime Count by City', color=TEXT, fontsize=14, fontweight='bold', pad=12)
    ax.tick_params(colors=TEXT, labelsize=8)
    ax.set_xticklabels(city_counts.index, rotation=35, ha='right', color=TEXT)
    for spine in ax.spines.values(): spine.set_visible(False)
    ax.yaxis.grid(True, color='#2d3748', linewidth=0.5)
    ax.set_axisbelow(True)
    bar_chart = fig_to_base64(fig)

    # Pie chart
    fig, ax = plt.subplots(figsize=(7, 5))
    fig.patch.set_facecolor(DARK_BG)
    ax.set_facecolor(DARK_BG)
    wedge_colors = COLORS[:len(crime_counts)]
    wedges, texts, autotexts = ax.pie(
        crime_counts.values, labels=crime_counts.index, autopct='%1.1f%%',
        colors=wedge_colors, startangle=140,
        wedgeprops={'edgecolor': DARK_BG, 'linewidth': 2},
        textprops={'color': TEXT, 'fontsize': 10}
    )
    for at in autotexts: at.set_color('#0f1117'); at.set_fontweight('bold')
    ax.set_title('Crime Type Distribution', color=TEXT, fontsize=14, fontweight='bold', pad=12)
    pie_chart = fig_to_base64(fig)

    # Line chart
    fig, ax = plt.subplots(figsize=(9, 4))
    fig.patch.set_facecolor(DARK_BG)
    ax.set_facecolor(CARD_BG)
    ax.plot(year_counts.index, year_counts.values, color=ACCENT, linewidth=2.5, marker='o',
            markersize=7, markerfacecolor='#ec4899', markeredgecolor='white', markeredgewidth=1.5)
    ax.fill_between(year_counts.index, year_counts.values, alpha=0.15, color=ACCENT)
    ax.set_title('Crime Trend Over Years', color=TEXT, fontsize=14, fontweight='bold', pad=12)
    ax.tick_params(colors=TEXT)
    for spine in ax.spines.values(): spine.set_visible(False)
    ax.yaxis.grid(True, color='#2d3748', linewidth=0.5)
    ax.set_axisbelow(True)
    line_chart = fig_to_base64(fig)

    return jsonify({'bar': bar_chart, 'pie': pie_chart, 'line': line_chart})

@app.route('/city/<city_name>')
def city_analysis(city_name):
    df = load_df()
    if df is None:
        return jsonify({'error': 'No dataset'}), 400

    city_df = df[df['City'] == city_name]
    if city_df.empty:
        return jsonify({'error': 'City not found'}), 404

    city_counts = df['City'].value_counts()
    all_counts = city_counts.values
    count = int(len(city_df))
    risk_label, risk_color, risk_emoji = get_risk_level(count, all_counts)

    crime_dist = city_df['Crime Domain'].value_counts().to_dict()
    year_trend = city_df.groupby('Year').size().to_dict()

    DARK_BG, CARD_BG, ACCENT, TEXT = '#0f1117', '#1a1f2e', '#6366f1', '#e2e8f0'
    COLORS = ['#6366f1','#ec4899','#f59e0b','#10b981','#3b82f6','#f43f5e']

    # City pie
    fig, ax = plt.subplots(figsize=(6, 4))
    fig.patch.set_facecolor(DARK_BG); ax.set_facecolor(DARK_BG)
    wedges, texts, autotexts = ax.pie(
        list(crime_dist.values()), labels=list(crime_dist.keys()),
        autopct='%1.1f%%', colors=COLORS[:len(crime_dist)], startangle=90,
        wedgeprops={'edgecolor': DARK_BG, 'linewidth': 2},
        textprops={'color': TEXT, 'fontsize': 10}
    )
    for at in autotexts: at.set_color('#0f1117'); at.set_fontweight('bold')
    ax.set_title(f'{city_name} – Crime Categories', color=TEXT, fontsize=12, fontweight='bold')
    city_pie = fig_to_base64(fig)

    # City trend
    years = sorted(year_trend.keys())
    vals = [year_trend[y] for y in years]
    fig, ax = plt.subplots(figsize=(7, 3.5))
    fig.patch.set_facecolor(DARK_BG); ax.set_facecolor(CARD_BG)
    ax.plot(years, vals, color=ACCENT, linewidth=2.5, marker='o',
            markersize=7, markerfacecolor='#ec4899', markeredgecolor='white', markeredgewidth=1.5)
    ax.fill_between(years, vals, alpha=0.2, color=ACCENT)
    ax.set_title(f'{city_name} – Year-wise Crime Trend', color=TEXT, fontsize=12, fontweight='bold')
    ax.tick_params(colors=TEXT); ax.set_xticks(years)
    for spine in ax.spines.values(): spine.set_visible(False)
    ax.yaxis.grid(True, color='#2d3748', linewidth=0.5); ax.set_axisbelow(True)
    city_line = fig_to_base64(fig)

    weapon_dist = {}
    if 'Weapon Used' in city_df.columns:
        weapon_dist = city_df['Weapon Used'].value_counts().head(5).to_dict()

    return jsonify({
        'city': city_name,
        'total': count,
        'risk_label': risk_label,
        'risk_color': risk_color,
        'risk_emoji': risk_emoji,
        'crime_dist': crime_dist,
        'year_trend': year_trend,
        'weapon_dist': weapon_dist,
        'city_pie': city_pie,
        'city_line': city_line
    })

@app.route('/predict/<city_name>')
def predict(city_name):
    df = load_df()
    if df is None:
        return jsonify({'error': 'No dataset'}), 400

    city_df = df[df['City'] == city_name]
    year_counts = city_df.groupby('Year').size().reset_index(name='Count')

    if len(year_counts) < 2:
        return jsonify({'error': 'Not enough data for prediction'}), 400

    X = year_counts['Year'].values.reshape(-1, 1)
    y = year_counts['Count'].values

    model = LinearRegression()
    model.fit(X, y)

    next_year = int(year_counts['Year'].max()) + 1
    predicted = max(0, int(model.predict([[next_year]])[0]))

    r2 = round(model.score(X, y), 3)

    DARK_BG, CARD_BG, ACCENT, TEXT = '#0f1117', '#1a1f2e', '#6366f1', '#e2e8f0'
    fig, ax = plt.subplots(figsize=(8, 4))
    fig.patch.set_facecolor(DARK_BG); ax.set_facecolor(CARD_BG)
    ax.plot(year_counts['Year'], y, color=ACCENT, linewidth=2.5, marker='o',
            markersize=7, markerfacecolor='white', label='Actual')
    x_ext = np.array(list(year_counts['Year']) + [next_year]).reshape(-1, 1)
    y_pred_line = model.predict(x_ext)
    ax.plot(x_ext.flatten(), y_pred_line, color='#f59e0b', linewidth=2,
            linestyle='--', label='Trend (Regression)')
    ax.scatter([next_year], [predicted], color='#ec4899', s=120, zorder=5,
               edgecolors='white', linewidths=1.5, label=f'Predicted {next_year}: {predicted:,}')
    ax.set_title(f'{city_name} – Crime Prediction ({next_year})', color=TEXT, fontsize=13, fontweight='bold')
    ax.tick_params(colors=TEXT); ax.set_xticks(list(year_counts['Year']) + [next_year])
    for spine in ax.spines.values(): spine.set_visible(False)
    ax.yaxis.grid(True, color='#2d3748', linewidth=0.5); ax.set_axisbelow(True)
    legend = ax.legend(facecolor=CARD_BG, edgecolor='#2d3748', labelcolor=TEXT)
    pred_chart = fig_to_base64(fig)

    city_counts = df['City'].value_counts()
    all_counts = city_counts.values
    risk_label, risk_color, risk_emoji = get_risk_level(predicted, all_counts)

    return jsonify({
        'city': city_name,
        'next_year': next_year,
        'predicted': predicted,
        'r2': r2,
        'risk_label': risk_label,
        'risk_color': risk_color,
        'risk_emoji': risk_emoji,
        'chart': pred_chart,
        'history': year_counts.to_dict(orient='records')
    })

@app.route('/report/<city_name>')
def generate_report(city_name):
    df = load_df()
    if df is None:
        return jsonify({'error': 'No dataset'}), 400

    city_df = df[df['City'] == city_name]
    city_counts = df['City'].value_counts()
    all_counts = city_counts.values
    total = len(city_df)
    risk_label, risk_color, risk_emoji = get_risk_level(total, all_counts)

    # Prediction
    year_counts = city_df.groupby('Year').size().reset_index(name='Count')
    predicted = None
    next_year = None
    if len(year_counts) >= 2:
        X = year_counts['Year'].values.reshape(-1, 1)
        y = year_counts['Count'].values
        model = LinearRegression()
        model.fit(X, y)
        next_year = int(year_counts['Year'].max()) + 1
        predicted = max(0, int(model.predict([[next_year]])[0]))

    report_path = os.path.join(app.config['REPORTS_FOLDER'], f'report_{city_name}.pdf')
    doc = SimpleDocTemplate(report_path, pagesize=A4,
                             rightMargin=50, leftMargin=50,
                             topMargin=50, bottomMargin=50)
    styles = getSampleStyleSheet()
    story = []

    title_style = ParagraphStyle('Title', parent=styles['Title'],
                                  fontSize=22, textColor=colors.HexColor('#6366f1'),
                                  spaceAfter=6)
    sub_style = ParagraphStyle('Sub', parent=styles['Normal'],
                                fontSize=11, textColor=colors.HexColor('#64748b'),
                                spaceAfter=20)
    h2_style = ParagraphStyle('H2', parent=styles['Heading2'],
                               fontSize=14, textColor=colors.HexColor('#1e293b'),
                               spaceBefore=16, spaceAfter=6)
    body_style = ParagraphStyle('Body', parent=styles['Normal'],
                                 fontSize=11, leading=16,
                                 textColor=colors.HexColor('#334155'))

    story.append(Paragraph(f"Crime Analysis Report – {city_name}", title_style))
    story.append(Paragraph(f"Generated on {datetime.now().strftime('%d %B %Y, %I:%M %p')}", sub_style))

    story.append(Paragraph("Summary Statistics", h2_style))
    summary_data = [
        ['Metric', 'Value'],
        ['City', city_name],
        ['Total Crime Records', f'{total:,}'],
        ['Risk Level', f'{risk_emoji} {risk_label} Risk'],
        ['Most Common Crime', city_df['Crime Domain'].value_counts().idxmax()],
    ]
    if predicted:
        summary_data.append([f'Predicted Crimes ({next_year})', f'{predicted:,}'])
    if 'Weapon Used' in city_df.columns:
        summary_data.append(['Most Used Weapon', city_df['Weapon Used'].value_counts().idxmax()])
    if 'Case Closed' in city_df.columns:
        closed_pct = round(city_df['Case Closed'].str.lower().eq('yes').mean() * 100, 1)
        summary_data.append(['Case Closure Rate', f'{closed_pct}%'])

    tbl = Table(summary_data, colWidths=[2.5*inch, 3.5*inch])
    tbl.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#6366f1')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,-1), 11),
        ('BACKGROUND', (0,1), (-1,-1), colors.HexColor('#f8fafc')),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.HexColor('#f8fafc'), colors.white]),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
        ('PADDING', (0,0), (-1,-1), 8),
        ('ALIGN', (1,0), (1,-1), 'CENTER'),
    ]))
    story.append(tbl)

    story.append(Paragraph("Year-wise Crime Count", h2_style))
    yr_data = [['Year', 'Crime Count']] + [[str(int(r['Year'])), str(r['Count'])] for _, r in year_counts.iterrows()]
    yr_tbl = Table(yr_data, colWidths=[2*inch, 2*inch])
    yr_tbl.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#0f172a')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,-1), 11),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.HexColor('#f8fafc'), colors.white]),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
        ('PADDING', (0,0), (-1,-1), 8),
        ('ALIGN', (1,1), (1,-1), 'CENTER'),
    ]))
    story.append(yr_tbl)

    if predicted:
        story.append(Spacer(1, 12))
        story.append(Paragraph("Prediction Result", h2_style))
        story.append(Paragraph(
            f"Using Linear Regression on historical data, the estimated crime count for "
            f"<b>{next_year}</b> in {city_name} is <b>{predicted:,}</b> incidents. "
            f"Risk Level: <b>{risk_emoji} {risk_label} Risk</b>.", body_style))

    doc.build(story)
    return send_file(report_path, as_attachment=True,
                     download_name=f'Crime_Report_{city_name}.pdf',
                     mimetype='application/pdf')

if __name__ == '__main__':
    app.run(debug=True, port=5000)
