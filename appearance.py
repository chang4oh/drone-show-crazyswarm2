#!/usr/bin/env python3
"""Set generated Gazebo appearance for the next launch."""
import argparse,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('setting',choices=['dark','lab','leds','envelopes','targets']);p.add_argument('value');a=p.parse_args()
    choices=['bright','normal'] if a.setting=='leds' else ['on','off']
    if a.value not in choices:p.error('Use '+ ' or '.join(choices))
    path=ROOT/('spec.json' if a.setting in ('envelopes','targets') else 'appearance.json');c=json.loads(path.read_text())
    key={'envelopes':'show_envelopes','targets':'show_targets','leds':'led_radius_m'}.get(a.setting,a.setting)
    c[key]=(.014 if a.value=='bright' else .009) if a.setting=='leds' else a.value=='on'
    path.write_text(json.dumps(c,indent=2)+'\n');print(f'Saved {a.setting}={a.value}. Applies at the NEXT simulation launch; the current window is unchanged. If flying, land before restarting.')
