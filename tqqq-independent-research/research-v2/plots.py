"""Build both historical study figures exclusively from archived base-scenario results."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt, ticker, dates as mdates
from matplotlib.lines import Line2D

OUT = Path(__file__).resolve().parent / 'out' / 'history'
INK, SUB, GRID = '#192A34', '#53636F', '#E0E6EA'
TEAL, AMBER, PLUM = '#00736F', '#AF591A', '#894684'


def style():
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'text.color':INK,
                         'axes.labelcolor':INK,'xtick.color':SUB,'ytick.color':SUB,
                         'axes.spines.top':False,'axes.spines.right':False,
                         'axes.spines.left':False,'axes.spines.bottom':False,'axes.axisbelow':True})


def axis_grid(ax):
    ax.grid(axis='y',color=GRID,lw=.75)
    ax.tick_params(axis='both',length=0,pad=5)


def header(fig,title,subtitle):
    fig.text(.075,.95,title,fontsize=19,weight='bold',va='top')
    fig.text(.075,.895,subtitle,fontsize=10,color=SUB,va='top')


def risk_plot():
    s = pd.read_csv(OUT / 'summary.csv').query("scenario=='base'").set_index('name')
    fig,axes = plt.subplots(1,2,sharey=True,figsize=(13,7.7))
    fig.subplots_adjust(left=.075,right=.973,bottom=.20,top=.745,wspace=.13)
    header(fig,'Net compound growth across comparable risks',
           '2018–2025 historical simulation   |   Static grids, phase A rules, year-by-year selectors and exploratory phase B rules')
    gridlines = [('QQQ','#436EA5','QQQ + BIL'),('QLD','#8A6C47','QLD + BIL'),
                 ('TQQQ','#8470A5','TQQQ + BIL'),('BAL','#4C805A','TQQQ + bonds + gold')]
    dynamic = s[~s.family.isin(['B','S','selector'])]
    b = s[s.family=='B']
    selects = s[s.family=='selector']
    points = [('QQQ',(-29,4)),('V21M',(-37,-15)),('BgoldM',(8,16)),
              ('BtrendGoldM',(-67,18)),('sta40',(10,4)),('dyn40',(9,-10))]
    for ax,metric,title,step in zip(axes,['vol','es'],['Annualized realized volatility','Daily expected shortfall (worst 5%)'],[10.,2.]):
        for sym,color,label in gridlines:
            # Grid weights 0, 5, ..., 100%. The 0% BAL endpoint has its own bond+gold allocation.
            ids = (['BAL_0'] if sym=='BAL' else ['BIL']) + [f'{sym}_{n}' for n in range(5,101,5)]
            if sym == 'BAL':
                ids[-1] = 'TQQQ_100'
            g = s.loc[ids]
            ax.plot(g[metric]*100,g.cagr*100,color=color,lw=1.25,alpha=.93,marker='.',ms=2.5,label=label)
        ax.scatter(dynamic[metric]*100,dynamic.cagr*100,s=16,color='#46A49F',edgecolors='none',alpha=.62,label='Phase A dynamic')
        ax.scatter(selects[metric]*100,selects.cagr*100,s=42,facecolors='white',edgecolors=INK,lw=1.05,marker='s',label='Annual selectors')
        ax.scatter(b[metric]*100,b.cagr*100,s=43,facecolors='white',edgecolors=AMBER,lw=1.3,marker='^',label='Phase B exploratory')
        for key,(dx,dy) in points:
            row=s.loc[key]
            xy=(100*row[metric],100*row.cagr)
            color=AMBER if row.family=='B' else TEAL if row.family=='V' else INK
            ax.annotate(key,xy,(dx,dy),textcoords='offset points',fontsize=8,color=color,fontweight='bold',
                        arrowprops={'arrowstyle':'-','lw':.7,'color':color,'shrinkB':3,'shrinkA':1},
                        bbox={'boxstyle':'round,pad=.16','facecolor':'white','edgecolor':'none','alpha':.92})
        axis_grid(ax)
        ax.set_title(title,loc='left',fontsize=12,weight='bold',pad=13)
        ax.xaxis.set_major_locator(ticker.MultipleLocator(step))
        for axis in [ax.xaxis,ax.yaxis]:
            axis.set_major_formatter(ticker.PercentFormatter(100,0))
        ax.set_xlim(-.2,76 if metric=='vol' else 11.3)
        ax.set_ylim(0,42)
    axes[0].yaxis.set_major_locator(ticker.MultipleLocator(5))
    axes[0].set_ylabel('Net CAGR',labelpad=8)
    handles,labels=axes[0].get_legend_handles_labels()
    fig.legend(handles,labels,loc='upper left',bbox_to_anchor=(.068,.847),ncol=7,
               frameon=False,handlelength=1.8,handletextpad=.45,columnspacing=1.3,fontsize=9)
    fig.text(.075,.104,'Lines connect static allocations at 5-point weight intervals. Points represent full-period net paths, including 5 bp per dollar traded.',
             color=SUB,fontsize=9)
    fig.text(.075,.068,'Phase B was designed after inspecting historical results. The plotted outcomes are descriptive comparisons.',
             color=SUB,fontsize=9)
    fig.savefig(OUT/'fig_risk.png',dpi=170,facecolor='white')
    plt.close(fig)


def paths():
    bundle=np.load(OUT/'base.npz')
    r=pd.DataFrame(bundle['ret'],index=pd.to_datetime(bundle['dates']),columns=bundle['names'])
    keys=['V21M','BgoldM','BgoldFixM','BtrendGoldM','TQQQ']
    labels=['V21M','BgoldM  ·  B','BgoldFixM  ·  B','BtrendGoldM  ·  B','TQQQ']
    colors=['#245CA1',AMBER,PLUM,TEAL,'#717780']
    fig,axes=plt.subplots(2,1,sharex=True,figsize=(11.7,8.25),height_ratios=[1.55,1])
    fig.subplots_adjust(left=.08,right=.975,bottom=.115,top=.77,hspace=.28)
    header(fig,'Account growth and losses from peak',
           '2018–2025 historical simulation   |   $100,000 initial capital   |   5 bp per dollar traded')
    nav = 100000 * (1+r[keys]).cumprod()
    nav.loc[nav.index[0]-pd.Timedelta(seconds=1)] = 100000.
    nav=nav.sort_index()
    for ax,data,title in zip(axes,[nav,nav/nav.cummax()-1],['Net account value   ·   log scale','Drawdown from prior peak']):
        for i,(key,label,c) in enumerate(zip(keys,labels,colors)):
            ax.plot(data.index,data[key],color=c,lw=1.2 if key!='TQQQ' else .95,
                    ls='--' if key=='BgoldFixM' else '-',alpha=.9,label=label,zorder=7-i)
        axis_grid(ax)
        ax.set_title(title,loc='left',fontsize=11,weight='bold',pad=9)
        ax.margins(x=0)
    ax=axes[0]
    ax.set_yscale('log')
    loc=np.array([50,75,100,150,250,500,750,1000,1500,2000])*1000.
    lo,hi=ax.get_ylim()
    ax.yaxis.set_major_locator(ticker.FixedLocator(loc[(loc>lo)&(loc<hi)]))
    ax.yaxis.set_major_formatter(ticker.FuncFormatter(lambda v,pos:f'${v/1e3:g}k' if v<1e6 else f'${v/1e6:g}m'))
    ax.yaxis.set_minor_locator(ticker.NullLocator())
    axes[1].set_ylim(-.85,.03)
    axes[1].yaxis.set_major_locator(ticker.MultipleLocator(.2))
    axes[1].yaxis.set_major_formatter(ticker.PercentFormatter(1,0))
    axes[1].set_xticks(pd.to_datetime([f'{year}-01-02' for year in range(2018,2026)]))
    axes[1].xaxis.set_major_formatter(mdates.DateFormatter('%Y'))
    fig.legend(*ax.get_legend_handles_labels(),loc='upper left',bbox_to_anchor=(.07,.855),
               ncol=5,frameon=False,fontsize=10,columnspacing=1.8)
    fig.text(.08,.043,'B marks phase B rules designed after inspecting historical results. Values include fund distributions and modeled trading costs.',
             color=SUB,fontsize=9)
    fig.savefig(OUT/'fig_paths.png',dpi=170,facecolor='white')
    plt.close(fig)


if __name__=='__main__':
    style()
    risk_plot()
    paths()
