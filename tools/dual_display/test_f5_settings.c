#include <assert.h>
#include <stdio.h>
#include "f5_settings.h"
int main(void){
 VoMonitor m[2]={0};strcpy(m[0].id,"display-a");strcpy(m[1].id,"display-b");
 m[0].available=m[1].available=1;m[0].desktop=(VoRect){0,0,2560,1440};m[1].desktop=(VoRect){2560,0,1920,1200};
 VoPreference saved={VO_MIRROR,VO_ULTRA,"display-a","display-b"},pending=saved;
 assert(vo_settings_validate(m,2,&pending,VO_EDIT_MODE)==VO_SETTINGS_OK);
 pending.mode=VO_SINGLE;assert(vo_settings_validate(m,2,&pending,VO_EDIT_MODE)==0);
 assert(!strcmp(pending.secondary,"display-b")); /* Hidden control retains value. */
 pending=saved;strcpy(pending.secondary,"display-a");assert(vo_settings_validate(m,2,&pending,VO_EDIT_SECONDARY)==VO_SETTINGS_SAME);
 pending=saved;m[1].available=0;assert(vo_settings_validate(m,2,&pending,0)==0);
 pending.aspect=VO_SUPER;assert(vo_settings_validate(m,2,&pending,VO_EDIT_ASPECT)==0);
 assert(vo_settings_validate(m,2,&pending,VO_EDIT_MODE)==VO_SETTINGS_SECONDARY);
 pending.mode=VO_SINGLE;assert(vo_settings_validate(m,1,&pending,VO_EDIT_MODE)==0);
 assert(saved.mode==VO_MIRROR&&saved.aspect==VO_ULTRA&&!strcmp(saved.secondary,"display-b")); /* Cancel never changed saved. */
 pending=saved;pending.mode=99;assert(vo_settings_validate(m,2,&pending,VO_EDIT_MODE)==VO_SETTINGS_MODE);
 pending=saved;pending.aspect=99;assert(vo_settings_validate(m,2,&pending,VO_EDIT_ASPECT)==VO_SETTINGS_ASPECT);
 m[1].available=1;m[0].primary=1;
 m[0].desktop=(VoRect){0,0,1919,1079};
 m[1].desktop=(VoRect){-2561,-43,2561,1441};
 VoMonitor prior[2]={m[0],m[1]};
 assert(vo_inventory_matches(prior,2,m,2));
 assert(!vo_inventory_matches(prior,2,m,1));
 pending=saved;
 assert(vo_swap_pending(m,2,&pending));
 assert(!strcmp(pending.primary,saved.secondary)&&!strcmp(pending.secondary,saved.primary));
 assert(vo_swap_pending(m,2,&pending)&&!strcmp(pending.primary,saved.primary));
 VoSelection plan;
 for(int mode=VO_VERSUS;mode<=VO_MIRROR;mode++){
  pending.mode=mode;
  assert(vo_select(m,2,&pending,31,&plan)&&plan.mode==mode);
  m[1].desktop.x++;
  assert(!vo_inventory_matches(prior,2,m,2));
  assert(!vo_swap_pending(m,2,&pending));
  assert(vo_settings_validate(m,2,&pending,VO_EDIT_MODE)==VO_SETTINGS_SAME);
  assert(vo_select(m,2,&pending,31,&plan)&&plan.mode==VO_SINGLE);
  m[1]=prior[1];m[1].available=0;
  assert(!vo_inventory_matches(prior,2,m,2));
  assert(vo_select(m,2,&pending,31,&plan)&&plan.mode==VO_SINGLE);
  m[1]=prior[1];m[1].primary=1;m[0].primary=0;
  assert(!vo_inventory_matches(prior,2,m,2));
  assert(vo_select(m,2,&pending,31,&plan)&&plan.mode==mode&&plan.primary==0);
  m[0]=prior[0];m[1]=prior[1];
 }
 pending.mode=VO_SINGLE;assert(!vo_swap_pending(m,2,&pending));
 VoMonitor reversed[2]={m[1],m[0]};
 assert(!vo_inventory_matches(prior,2,reversed,2));
 assert(vo_select(reversed,2,&saved,31,&plan)&&plan.primary==1&&plan.secondary==0);
 puts("PASS pending/cancel isolation, independent monitor validation, hidden secondary retention, missing-monitor preference preservation and invalid values");
 return 0;
}
