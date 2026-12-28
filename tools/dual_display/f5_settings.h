#ifndef VO_F5_SETTINGS_H
#define VO_F5_SETTINGS_H
#include "mode_config.h"
/* Pending preferences are separate from the running game and parent F5 state. */
enum { VO_EDIT_MODE=1, VO_EDIT_PRIMARY=2, VO_EDIT_SECONDARY=4, VO_EDIT_ASPECT=8 };
enum { VO_SETTINGS_OK, VO_SETTINGS_MODE, VO_SETTINGS_ASPECT,
       VO_SETTINGS_PRIMARY, VO_SETTINGS_SECONDARY, VO_SETTINGS_SAME };
static int vo_settings_validate(const VoMonitor *m,unsigned n,const VoPreference *p,unsigned dirty){
 if(!dirty)return VO_SETTINGS_OK; /* Opening/closing must preserve saved fallback requests. */
 if(p->mode<VO_SINGLE||p->mode>VO_MIRROR)return VO_SETTINGS_MODE;
 if(p->aspect<VO_ORIGINAL||p->aspect>VO_SUPER)return VO_SETTINGS_ASPECT;
 /* Unrelated edits must not erase or reject a temporarily missing saved pair. */
 if(!(dirty&(VO_EDIT_MODE|VO_EDIT_PRIMARY|VO_EDIT_SECONDARY)))return VO_SETTINGS_OK;
 int a=vo_find(m,n,p->primary);
 if(a<0||!m[a].available)return VO_SETTINGS_PRIMARY;
 if(p->mode==VO_SINGLE)return VO_SETTINGS_OK;
 int b=vo_find(m,n,p->secondary);
 if(b<0||!m[b].available)return VO_SETTINGS_SECONDARY;
 if(a==b||!strcmp(p->primary,p->secondary))return VO_SETTINGS_SAME;
 /* Use the same containment and overlap checks as launch. */
 VoOutput outputs[2];
 return vo_plan(m,n,p->primary,p->secondary,outputs)==VO_DUAL_READY?VO_SETTINGS_OK:VO_SETTINGS_SAME;
}

/* Combo box indices refer to the opening snapshot, even if Windows later
 * enumerates the same displays in a different order. */
static inline int vo_inventory_matches(const VoMonitor *before,unsigned n,const VoMonitor *after,unsigned size){
 if(!n||n!=size||n>VO_MAX_MONITORS)return 0;
 for(unsigned i=0;i<n;i++){
  VoRect a=before[i].desktop,b=after[i].desktop;
  if(strcmp(before[i].id,after[i].id)||before[i].available!=after[i].available||
     before[i].primary!=after[i].primary||a.x!=b.x||a.y!=b.y||a.w!=b.w||a.h!=b.h)return 0;
 }
 return 1;
}
static inline int vo_swap_pending(const VoMonitor *m,unsigned n,VoPreference *p){
 if(p->mode!=VO_VERSUS&&p->mode!=VO_MIRROR)return 0;
 VoOutput pair[2];
 if(vo_plan(m,n,p->primary,p->secondary,pair)!=VO_DUAL_READY)return 0;
 strcpy(p->primary,m[pair[1].monitor].id);
 strcpy(p->secondary,m[pair[0].monitor].id);
 return 1;
}
#endif
