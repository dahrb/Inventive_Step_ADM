import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11})

# palette
E_ADM = "#5B7FB4"; C_ADM = "#DCE6F5"; C_AF = "#EFF3FA"
C_SUB = "#E7EEF8"; E_SUB = "#5B7FB4"
C_LLM = "#D6ECDD"; E_LLM = "#4E9E6A"
C_DEC = "#EAEAEA"; E_DEC = "#7A7A7A"
C_PANEL = "#FBFBFB"; E_PANEL = "#B8B8B8"
C_DOC = "#EFEFEF"; E_DOC = "#9A9A9A"
C_APP = "#CDE6E4"; E_APP = "#3E8E86"   # appeal  (teal)
C_CLM = "#F6E4C0"; E_CLM = "#C9A64B"   # claims  (amber)
C_CPA = "#E7D9EC"; E_CPA = "#9B6FB0"   # CPA     (mauve)
C_FEA = "#FBE3D4"; E_FEA = "#D08A54"   # features (peach)
C_PP  = "#E1E0F0"; E_PP  = "#6E69AE"   # partial problems (lavender)
NODE = "#FFFFFF"

fig, ax = plt.subplots(figsize=(15.4, 9.6))
ax.set_xlim(0, 15.4); ax.set_ylim(0, 9.6); ax.axis("off")

def box(x, y, w, h, fc, ec, r=0.07, lw=1.3, z=2, ls="-"):
    ax.add_patch(FancyBboxPatch((x, y), w, h,
        boxstyle=f"round,pad=0.02,rounding_size={r}", fc=fc, ec=ec, lw=lw, zorder=z, ls=ls))

def txt(x, y, s, size=11, w="normal", c="#222", ha="center", va="center", style="normal", z=4, bg=None):
    kw = {}
    if bg is not None:
        kw["bbox"] = dict(boxstyle="round,pad=0.18", fc=bg, ec="none")
    ax.text(x, y, s, fontsize=size, fontweight=w, color=c, ha=ha, va=va, fontstyle=style, zorder=z, **kw)

def arrow(p, q, c="#333", lw=1.6, style="-|>", ls="-", rad=0.0, ms=13):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle=style, mutation_scale=ms,
        lw=lw, color=c, zorder=3, ls=ls, connectionstyle=f"arc3,rad={rad}"))

def node(x, y, s, w=1.05, h=0.5, size=8.5, fc=NODE, ec=E_ADM):
    box(x-w/2, y-h/2, w, h, fc, ec, r=0.05, lw=1.1); txt(x, y, s, size)

def link(a, b, c="#5B7FB4", lw=1.3):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-", lw=lw, color=c, zorder=1))

def chip(x, y, s, fc, ec, w=1.1, h=0.5, size=8):
    box(x-w/2, y-h/2, w, h, fc, ec, r=0.06, lw=1.2); txt(x, y, s, size)

# ================= column headers =================
for cx, cl in [(1.2, "issues"), (4.35, "abstract factors"),
               (7.0, "base-level factors")]:
    txt(cx, 9.25, cl, 9, "normal", "#8a8a8a", style="italic")

# ================= main hierarchy (left-to-right) =================
inv = (1.2, 8.55); nov = (1.2, 7.55); obv = (2.55, 7.55)
otp = (4.35, 8.55); rtc = (4.35, 7.15); si = (4.35, 5.85)
for a, b in [(inv, nov), (inv, obv), (obv, otp), (obv, rtc), (obv, si)]:
    link(a, b)
node(*inv, "InvStep", fc=C_ADM)
node(*nov, "Novelty", fc=C_ADM); node(*obv, "Obviousness", w=1.25, fc=C_ADM)
node(*otp, "Objective\ntech. problem", w=1.35, size=7.8, fc=C_AF)
node(*rtc, "Reliable tech.\ncontribution", w=1.4, size=7.8, fc=C_AF)
node(*si, "Secondary\nindicators", w=1.35, size=7.8, fc=C_AF)

# --- top branch: OTP -> partial problems (algorithmic for-loop) -> Sub-ADM 2 ---
pp = (6.95, 8.55)
link(otp, (pp[0]-1.0, pp[1]))
box(pp[0]-1.0, pp[1]-0.46, 2.0, 0.92, C_PP, E_PP, r=0.06, lw=1.3)
txt(pp[0], pp[1]+0.25, "partial problems", 7.8, "bold", "#45407e")
txt(pp[0], pp[1]-0.03, r"$p_1,\ p_2,\ \dots,\ p_n$", 9, c="#45407e")
txt(pp[0], pp[1]-0.29, "(aggregate effects)", 6.8, c="#45407e", style="italic")

# --- bottom branch: Secondary indicators -> base-level factors (LLM) ---
bsi = (6.05, 5.85)
link(si, bsi)
box(bsi[0]-0.34, bsi[1]-0.2, 0.68, 0.4, NODE, E_ADM, r=0.04, lw=1.0); txt(*bsi, "• • •", 9, c=E_ADM)
txt(6.05, 5.30, "answered directly\nby the LLM", 7.2, c="#7a7a7a", style="italic")

# --- middle branch: the ALGORITHMIC feature node (for-loop into Sub-ADM 1) ---
feat = (6.95, 7.15)
link(rtc, (feat[0]-1.0, feat[1]))
box(feat[0]-1.0, feat[1]-0.46, 2.0, 0.92, C_FEA, E_FEA, r=0.06, lw=1.3)
txt(feat[0], feat[1]+0.25, "distinguishing features", 7.8, "bold", "#8a4f24")
txt(feat[0], feat[1]-0.03, r"$f_1,\ f_2,\ \dots,\ f_n$", 9, c="#8a4f24")
txt(feat[0], feat[1]-0.29, "(claims $\\Delta$ CPA)", 6.8, c="#8a4f24", style="italic")

# ================= sub-ADMs (right) =================
def subadm(x0, y0, w, h, title, root_lbl, fac_lbl):
    box(x0, y0, w, h, C_SUB, E_SUB, r=0.06, lw=1.4)
    txt(x0+0.15, y0+h-0.22, title, 9.2, "bold", "#26456e", ha="left")
    yc = y0 + 0.55
    r = (x0+1.1, yc); f = (x0+2.55, yc); d = (x0+3.75, yc)
    link(r, f); link(f, d)
    node(*r, root_lbl, w=1.7, size=7.6, fc=NODE, ec=E_SUB)
    node(*f, fac_lbl, w=1.5, size=7.6, fc=C_AF, ec=E_SUB)
    box(d[0]-0.5, yc-0.2, 1.0, 0.4, NODE, E_SUB, r=0.04, lw=1.0)
    txt(d[0], yc, "• • •", 9, c=E_SUB); txt(d[0], yc-0.4, "base-level factors", 6.8, c="#7a7a7a")
    return (x0, y0+h*0.5)

s2 = subadm(9.55, 7.95, 5.2, 1.45, "Sub-ADM 2  –  objective technical problem",
            "objective\ntech. problem", "OTP\nformulation")
s1 = subadm(10.2, 6.45, 5.0, 1.45, "Sub-ADM 1  –  technical contributions",
            "reliable tech.\ncontribution", "contribution\ntype")

# top branch (partial problems) -> Sub-ADM 2  (the for-loop)
arrow((pp[0]+1.0, pp[1]+0.05), (s2[0], s2[1]+0.30), c=E_PP, lw=1.6)
txt((pp[0]+1.0+s2[0])/2, (pp[1]+0.05+s2[1]+0.30)/2, "for each\npartial problem",
    7.2, "bold", "#45407e", bg="white")
arrow((s2[0]-0.02, s2[1]-0.32), (pp[0]+0.95, pp[1]-0.42), c=E_PP, lw=1.1, ls=(0, (3, 2)), rad=-0.28)
txt((pp[0]+0.95+s2[0])/2, pp[1]-0.72, "aggregate", 6.8, c="#45407e", style="italic", bg="white")
# feature node -> Sub-ADM 1  (the for-loop)
arrow((feat[0]+1.0, feat[1]+0.05), (s1[0], s1[1]+0.30), c=E_FEA, lw=1.6)
txt((feat[0]+1.0+s1[0])/2, (feat[1]+0.05+s1[1]+0.30)/2, r"for each feature $f_i$",
    7.4, "bold", "#8a4f24", bg="white")
arrow((s1[0]-0.02, s1[1]-0.32), (feat[0]+0.95, feat[1]-0.42), c=E_FEA, lw=1.1, ls=(0, (3, 2)), rad=-0.28)
txt((feat[0]+0.95+s1[0])/2, feat[1]-0.72, "aggregate", 6.8, c="#8a4f24", style="italic", bg="white")

# --- LLM legend: every base-level factor is answered by the LLM ---
sw = (7.95, 5.05)
box(sw[0]-0.34, sw[1]-0.2, 0.68, 0.4, NODE, E_ADM, r=0.04, lw=1.0); txt(*sw, "• • •", 9, c=E_ADM)
llm = (9.65, 5.05)
box(llm[0]-0.6, llm[1]-0.3, 1.2, 0.6, C_LLM, E_LLM, r=0.06, lw=1.3)
txt(*llm, "LLM", 9.5, "bold", "#2c6a44")
arrow((sw[0]+0.36, sw[1]+0.1), (llm[0]-0.62, llm[1]+0.1), c="#777", lw=1.2)
arrow((llm[0]-0.62, llm[1]-0.1), (sw[0]+0.36, sw[1]-0.1), c="#777", lw=1.2)
txt((sw[0]+llm[0])/2, sw[1]+0.30, "question", 6.6, c="#777")
txt((sw[0]+llm[0])/2, sw[1]-0.30, "answer", 6.6, c="#777")
txt(8.8, 4.58, "every base-level factor (main ADM & both sub-ADMs) is posed to the LLM",
    7.4, c="#555", style="italic")

# divider
ax.plot([0.3, 15.1], [4.35, 4.35], color="#d0d0d0", lw=1.0, zorder=0)

# ================= BOTTOM-LEFT: case documents =================
txt(0.4, 4.15, "Case documents", 10.5, "bold", "#333", ha="left")

def prov(y, doc_lbl, arrow_lbl, chip_lbl, cfc, cec):
    box(0.5, y-0.42, 1.7, 0.84, C_DOC, E_DOC, r=0.05, lw=1.2)
    txt(1.35, y, doc_lbl, 7.6, c="#555")
    arrow((2.2, y), (3.2, y), c="#888", lw=1.3)
    txt(2.7, y+0.22, arrow_lbl, 6.6, c="#888", style="italic")
    chip(3.85, y, chip_lbl, cfc, cec, w=1.3, h=0.62, size=8.5)

prov(3.45, "Board of Appeal\ndecision", "summary of facts", "appeal", C_APP, E_APP)
prov(2.35, "patent application", "claims", "claims", C_CLM, E_CLM)
prov(1.25, "prior-art reference", "closest ref.", "CPA", C_CPA, E_CPA)

# --- configuration brackets: which documents each config provides ---
txt(6.1, 4.15, "grouped into input configurations", 10.5, "bold", "#333", ha="center")

def brace(x, y0, y1, label, lx, c="#666"):
    ax.plot([x, x], [y0, y1], color=c, lw=1.6, zorder=3)
    ax.plot([x-0.12, x], [y1, y1], color=c, lw=1.6, zorder=3)
    ax.plot([x-0.12, x], [y0, y0], color=c, lw=1.6, zorder=3)
    m = (y0 + y1) / 2
    ax.plot([x, x+0.14], [m, m], color=c, lw=1.6, zorder=3)
    txt(lx, m, label, 9.5, "bold", "#333", ha="left")

brace(4.90, 3.14, 3.76, "config 1", 5.10)
brace(4.90, 0.94, 2.66, "config 2", 5.10)
brace(6.95, 0.94, 3.76, "config 3", 7.15)

# ================= BOTTOM-RIGHT: models =================
box(8.95, 0.85, 5.55, 2.95, C_PANEL, E_PANEL, r=0.05, lw=1.2, z=1)
txt(9.25, 3.45, "Models", 10.5, "bold", "#333", ha="left")
for i, m in enumerate(["gpt-oss-120b", "Llama-3.3-70B", "Qwen-3-80B", "Qwen-FT (QLoRA)"]):
    yy = 2.92 - i * 0.46
    chip(9.6, yy, "", C_LLM, E_LLM, w=0.30, h=0.30)
    txt(9.9, yy, m, 9, c="#333", ha="left")
txt(9.25, 1.05, "each configuration × model is run through the full ADM",
    7.6, c="#555", style="italic", ha="left")

base = "/tmp/claude-19259/-mnt-scratch-users-sgdbareh-ADM-JURIX/a98d5607-f34c-4ffa-891a-4395ab787c1c/scratchpad/sysfig3"
fig.savefig(base+".png", dpi=150, bbox_inches="tight")
fig.savefig(base+".pdf", bbox_inches="tight")
print("saved")
