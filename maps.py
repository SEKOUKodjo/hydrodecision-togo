"""
Cartes Plotly (MapLibre, sans cle API) adaptees au theme et a la langue.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

import config as K
import data as D
from i18n import tr, cat, mod, GROUPE_LABEL
import notes as N

FONT = "Inter, system-ui, -apple-system, 'Segoe UI', sans-serif"
CENTER = {"lat": 8.62, "lon": 0.95}


def fmt(v, dec=0):
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "–"
    return f"{v:,.{dec}f}".replace(",", " ")


def base(fig: go.Figure, theme: str, height=330, legend=True, margin=None) -> go.Figure:
    ink = K.INK[theme]
    fig.update_layout(
        height=height, template="none", font=dict(family=FONT, size=12, color=ink["text"]),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        margin=margin or dict(l=10, r=16, t=10, b=10), showlegend=legend,
        legend=dict(orientation="h", y=-0.12, x=0, font=dict(size=11, color=ink["muted"]), bgcolor="rgba(0,0,0,0)"),
        hoverlabel=dict(font=dict(family=FONT, size=12), bgcolor="#ffffff" if theme == "light" else "#222b36",
                        bordercolor=ink["axis"], font_color=ink["text"]),
        bargap=0.28,
    )
    fig.update_layout(legend_traceorder="normal")
    ax = dict(gridcolor=ink["grid"], zerolinecolor=ink["axis"], linecolor=ink["axis"],
              tickfont=dict(color=ink["muted"], size=11), title_font=dict(color=ink["muted"], size=11),
              automargin=True)
    fig.update_xaxes(**ax)
    fig.update_yaxes(**ax)
    return fig


def empty(theme, lang, height=300):
    fig = go.Figure()
    fig.add_annotation(text=tr("no_data", lang), showarrow=False, font=dict(size=13, color=K.INK[theme]["muted"]))
    fig.update_xaxes(visible=False); fig.update_yaxes(visible=False)
    return base(fig, theme, height, legend=False)


def map_style(fig, basemap, theme, height, zoom=5.75, center=None, decalage_px=0):
    styles = {"clair": "carto-positron", "sombre": "carto-darkmatter", "osm": "open-street-map", "aucun": "white-bg"}
    c = dict(center or CENTER)
    if decalage_px:  # decale le territoire vers la droite (panneau de filtres pose a gauche de la carte)
        c["lon"] = c["lon"] - decalage_px * 360 / (512 * 2 ** zoom)
    # la carte ne peut pas sortir des environs du Togo
    layout = dict(center=c, zoom=zoom, bounds=dict(west=-5.5, east=4.5, south=4.6, north=12.4))
    if basemap == "sat":
        layout.update(style="white-bg", layers=[dict(
            below="traces", sourcetype="raster", sourceattribution="Esri World Imagery",
            source=["https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"])])
    elif basemap == "aucun":
        bg = "#ffffff" if theme == "light" else "#16212B"
        layout["style"] = {"version": 8, "sources": {}, "layers": [
            {"id": "bg", "type": "background", "paint": {"background-color": bg}}]}
    else:
        layout["style"] = styles.get(basemap, "carto-positron")
    fig.update_layout(map=layout, height=height, margin=dict(l=0, r=0, t=0, b=0),
                      paper_bgcolor="rgba(0,0,0,0)", font=dict(family=FONT, color=K.INK[theme]["text"]),
                      legend=dict(orientation="v", x=0.01, y=0.01, yanchor="bottom",
                                  bgcolor="rgba(255,255,255,0.85)" if theme == "light" else "rgba(23,33,43,0.85)",
                                  font=dict(size=11)))
    return fig


def zoom_for(region, pref, commune=None):
    if commune:
        sub = D.POINTS[D.POINTS["commune_key"] == commune]
        z = 9.6
    elif pref:
        sub = D.POINTS[D.POINTS["pref_key"] == pref]
        z = 8.3
    elif region:
        sub = D.POINTS[D.POINTS["region"] == region]
        z = 7.2
    else:
        return 5.75, CENTER
    sub = sub.dropna(subset=["lon"])
    if sub.empty:
        return 5.75, CENTER
    return z, {"lat": float(sub["lat"].median()), "lon": float(sub["lon"].median())}


def choropleth(agg: pd.DataFrame, level: str, value: str, label: str, theme, lang, basemap,
               height=480, scale="seq", region=None, pref=None, extra_traces=None, cmin=None, cmax=None,
               hover_fmt=":,.0f", commune=None, note="territoire", decalage_px=0):
    geo_level = "canton" if level in ("canton", "commune") else level
    d = agg.dropna(subset=[value])
    if d.empty:
        return empty(theme, lang, height)
    if scale == "div":
        cs = list(zip([0, .25, .5, .75, 1], K.DIVERGE[theme]))
    elif scale == "prio":
        cs = [[0, K.STATUS["good"]], [0.3, K.STATUS["good"]], [0.3, K.STATUS["warning"]], [0.45, K.STATUS["warning"]],
              [0.45, K.STATUS["serious"]], [0.6, K.STATUS["serious"]], [0.6, K.STATUS["critical"]], [1, K.STATUS["critical"]]]
    else:
        cs = list(zip(np.linspace(0, 1, len(K.SEQ_BLUE)), K.SEQ_BLUE))
    zmin = cmin if cmin is not None else float(np.nanpercentile(d[value], 2))
    zmax = cmax if cmax is not None else float(np.nanpercentile(d[value], 98))
    line_col = "rgba(255,255,255,0.7)" if theme == "light" else "rgba(10,10,10,0.6)"
    fn = {"territoire": N.territoire, "priorite": N.priorite, "risque": N.risque_canton, "fiche": N.fiche}.get(note)
    textes = [N.accord(fn(r, lang)) for _, r in d.iterrows()] if fn else None
    fig = go.Figure(go.Choroplethmap(
        text=textes,
        geojson=D.GEO[geo_level], locations=d["geo_id"], z=d[value], featureidkey="id",
        colorscale=cs, zmin=zmin, zmax=zmax, marker=dict(opacity=0.82, line=dict(width=0.6, color=line_col)),
        customdata=np.c_[d["nom"], d["n_bat"], d["pop_ref"]],
        hovertemplate="<b>%{customdata[0]}</b><br>" + label + " : %{z" + hover_fmt + "}<br>"
        + tr("c_bat", lang) + " : %{customdata[1]:,.0f}<br>" + tr("c_pop_info", lang) + " : %{customdata[2]:,.0f}<extra></extra>",
        colorbar=dict(title=dict(text=label, side="right", font=dict(size=11)), thickness=10, len=0.55, x=0.99,
                      tickfont=dict(size=10, color=K.INK[theme]["muted"]), outlinewidth=0),
        name=label, showlegend=False))
    for t in extra_traces or []:
        fig.add_trace(t)
    zoom, center = zoom_for(region, pref, commune)
    return map_style(fig, basemap, theme, height, zoom, center, decalage_px)


def points_layers(pts: pd.DataFrame, theme, lang, groups=(0, 1, 2), size=5, only_exposed=False):
    traces = []
    p = pts[pts["eau_potable"] & pts["lon"].notna()]
    if only_exposed:
        p = p[p["expose"]]
    p = p.assign(g=p["code"].astype(str).map(K.TYPE_GROUPE))
    for g in groups:
        s = p[p["g"] == g]
        if s.empty:
            continue
        lab = GROUPE_LABEL[g][0 if lang == "fr" else 1]
        traces.append(go.Scattermap(
            lon=s["lon"], lat=s["lat"], mode="markers", name=f"{lab} ({fmt(len(s))})",
            marker=dict(size=size, color=K.CAT[theme][g], opacity=0.85),
            customdata=np.c_[s["code"].astype(str).map(lambda c: cat(c, lang)), s["canton_label"], s["prefecture"].astype(str),
                             s["risque"].astype(str).map(lambda v: mod(v, lang))],
            hovertemplate="<b>%{customdata[0]}</b><br>%{customdata[1]} · %{customdata[2]}<br>"
            + tr("nav_inondation", lang) + " : %{customdata[3]}<extra></extra>"))
    return traces


def map_points(pts, theme, lang, basemap, groups, region, pref, height=520, commune=None):
    traces = points_layers(pts, theme, lang, groups, size=4 if len(pts) > 8000 else 6)
    if not traces:
        return empty(theme, lang, height)
    fig = go.Figure(traces)
    zoom, center = zoom_for(region, pref, commune)
    return map_style(fig, basemap, theme, height, zoom, center)


def map_risque(agg_c, pts, theme, lang, basemap, region, pref, show_cells=True, show_pts=True, height=540,
               commune=None):
    extra = []
    if show_cells:
        c = D.FRI_HI
        extra.append(go.Scattermap(lon=c["lon"], lat=c["lat"], mode="markers", name=tr("cellules_risque", lang),
                                   marker=dict(size=6, color=[K.RISQUE_COULEUR[x] for x in c["classe"]], opacity=0.75),
                                   hoverinfo="skip"))
    if show_pts:
        p = pts[pts["eau_potable"] & pts["expose"] & pts["lon"].notna()]
        extra.append(go.Scattermap(lon=p["lon"], lat=p["lat"], mode="markers",
                                   name=f"{tr('points_exposes', lang)} ({fmt(len(p))})",
                                   marker=dict(size=6, color=K.CAT[theme][0], opacity=0.9),
                                   customdata=np.c_[p["code"].astype(str).map(lambda x: cat(x, lang)), p["canton_label"],
                                                    p["risque"].astype(str).map(lambda v: mod(v, lang)), p["fri"]],
                                   hovertemplate="<b>%{customdata[0]}</b><br>%{customdata[1]}<br>%{customdata[2]} (FRI %{customdata[3]:.3f})<extra></extra>"))
    d = agg_c.copy()
    d["fri_aff"] = d["fri_moy"]
    fig = choropleth(d, "canton", "fri_aff", tr("i_fri", lang), theme, lang, basemap, height, scale="seq",
                     region=region, pref=pref, extra_traces=extra, hover_fmt=":.4f", commune=commune, note="risque")
    return fig


def contour_critiques(cids, lang):
    """Contour rouge des cantons critiques (sans remplissage, sans infobulle)."""
    if not len(cids):
        return []
    return [go.Choroplethmap(geojson=D.GEO["canton"], locations=list(cids), z=[1] * len(cids), featureidkey="id",
                             colorscale=[[0, "rgba(0,0,0,0)"], [1, "rgba(0,0,0,0)"]], showscale=False,
                             marker=dict(line=dict(width=2.2, color=K.STATUS["critical"])), hoverinfo="skip",
                             name=tr("contour_crit", lang), showlegend=False)]
