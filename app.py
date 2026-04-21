from flask import Flask, render_template, request, jsonify
import pandas as pd
from datetime import datetime
import os

app = Flask(__name__)

CSV_PATH = os.path.join(os.path.dirname(__file__), "fir_data.csv")


def load_data():
    df = pd.read_csv(CSV_PATH)
    df["status"]     = df["status"].str.strip().str.title()
    df["crime_type"] = df["crime_type"].str.strip().str.title()
    df["district"]   = df["district"].str.strip().str.title()
    df["date_filed"] = pd.to_datetime(df["date_filed"].str.strip(), errors="coerce")
    return df


def next_fir_number(df):
    year   = datetime.now().year
    prefix = f"FIR-{year}-"
    nums   = []
    for v in df["fir_number"].dropna().astype(str):
        if v.startswith(prefix):
            try:
                nums.append(int(v.split("-")[-1]))
            except ValueError:
                pass
    return f"{prefix}{str((max(nums) + 1) if nums else 1).zfill(3)}"


@app.route("/")
def dashboard():
    df = load_data()

    # --- unfiltered dropdown lists ---
    all_districts = sorted(df["district"].dropna().unique().tolist())
    all_crimes    = sorted(df["crime_type"].dropna().unique().tolist())
    all_officers  = sorted(df["officer_assigned"].dropna().unique().tolist())

    # --- read & normalise filter params (title-case to match df) ---
    sel_district = request.args.get("district", "").strip().title()
    sel_crime    = request.args.get("crime",    "").strip().title()

    # --- apply filters ---
    filt = df.copy()
    if sel_district:
        filt = filt[filt["district"] == sel_district]
    if sel_crime:
        filt = filt[filt["crime_type"] == sel_crime]

    # --- KPIs ---
    total_firs          = len(filt)
    investigating_count = int((filt["status"] == "Under Investigation").sum())
    closed_count        = int((filt["status"] == "Closed").sum())

    # --- status breakdown ---
    status_df = (filt.groupby("status", as_index=False)
                     .size().rename(columns={"size": "total"})
                     .sort_values("total", ascending=False))
    s_sum = status_df["total"].sum()
    status_df["pct"] = ((status_df["total"] / s_sum * 100)
                        .round(1).fillna(0) if s_sum else 0)

    # --- top crimes ---
    crime_df = (filt.groupby("crime_type", as_index=False)
                    .size().rename(columns={"size": "total"})
                    .sort_values("total", ascending=False).head(5))

    # --- districts ---
    district_df = (filt.groupby("district", as_index=False)
                       .size().rename(columns={"size": "total"})
                       .sort_values("total", ascending=False))
    d_sum = district_df["total"].sum()
    district_df["pct"] = ((district_df["total"] / d_sum * 100)
                          .round(1).fillna(0) if d_sum else 0)

    # --- monthly trend (skip NaT rows) ---
    filt2 = filt.copy()
    filt2["month"] = filt2["date_filed"].dt.to_period("M").astype(str)
    trend_df = (filt2[filt2["month"] != "NaT"]
                .groupby("month", as_index=False)
                .size().rename(columns={"size": "total"})
                .sort_values("month"))

    return render_template(
        "dashboard/fir_dashboard.html",
        status              = status_df.to_dict(orient="records"),
        crimes              = crime_df.to_dict(orient="records"),
        districts           = district_df.to_dict(orient="records"),
        trend               = trend_df.to_dict(orient="records"),
        total_firs          = total_firs,
        investigating_count = investigating_count,
        closed_count        = closed_count,
        last_etl_run        = datetime.now().strftime("%d %b %Y, %H:%M"),
        all_districts       = all_districts,
        all_crimes          = all_crimes,
        all_officers        = all_officers,
        sel_district        = sel_district,
        sel_crime           = sel_crime,
    )


@app.route("/register", methods=["POST"])
def register():
    data     = request.get_json()
    existing = pd.read_csv(CSV_PATH)
    fir_num  = next_fir_number(existing)

    # build row keyed exactly to CSV columns — nothing hardcoded
    col_to_form = {
        "fir_number":       fir_num,
        "date_filed":       data.get("date_filed",       "").strip(),
        "complainant_name": data.get("complainant_name", "").strip(),
        "accused_name":     data.get("accused_name",     "").strip(),
        "crime_type":       data.get("crime_type",       "").strip().title(),
        "location":         data.get("location",         "").strip(),
        "district":         data.get("district",         "").strip().title(),
        "status":           data.get("status",           "Open").strip().title(),
        "officer_assigned": data.get("officer_assigned", "").strip(),
        "description":      data.get("description",      "").strip(),
    }

    # only write columns that exist in the CSV — auto-adapts to any schema
    new_row = {col: col_to_form.get(col, "") for col in existing.columns}

    df_out = pd.concat([existing, pd.DataFrame([new_row])], ignore_index=True)
    df_out.to_csv(CSV_PATH, index=False)

    return jsonify({"success": True, "fir_number": fir_num})


if __name__ == "__main__":
    app.run(debug=True)