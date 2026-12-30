import frames from '../data/kehys.json';
import tones from '../data/savy.json';
import { parseLocalizedField, resolveImagePaths, type Lang } from './gallery-config';

function picture(entry: any, lang: Lang) {
  const { src, srcMob, full } = resolveImagePaths(entry.kuva);
  const w = Number(entry.width) || 3000;
  const h = Number(entry.height) || 2000;
  // The long edge of the R2 and local variants is fixed, so portraits are narrower.
  const ratio = Math.min(1, w / h);
  const small = Math.min(w, Math.round((full.startsWith('http') ? 600 : 800) * ratio));
  const large = Math.min(w, Math.round(1600 * ratio));
  const srcset = [`${srcMob} ${small}w`, large > small ? `${src} ${large}w` : '', w > large ? `${full} ${w}w` : '']
    .filter(Boolean).join(', ');
  // Ratio of a picture that needs a hairline; `kehys: true/false` in the data overrides the measurement.
  const measured = (frames as Record<string, number>)[entry.kuva];
  const frame = entry.kehys === false ? 0 : measured ?? (entry.kehys ? w / h : 0);
  return { frame, tone: soften(calmRed((tones as Record<string, string>)[entry.kuva] ?? '#808080')), src, srcset, full, thumb: srcMob, width: w, height: h, alt: parseLocalizedField(entry.alt_text || '', lang) };
}

export function toViewerItems(dataset: any[], lang: Lang) {
  return dataset
    .filter(item => item.tyyppi !== 'teksti' && (item.kuva || item.images?.length))
    .map(item => ({
      images: (item.layout === 'diptych' ? item.images : [item]).map((e: any) => picture(e, lang)),
      title: parseLocalizedField(item.otsikko || '', lang),
      place: parseLocalizedField(item.paikka || '', lang),
      series: item.series || 'all',
    }));
}

/** Punainen näkyy taustassa muita värejä voimakkaampana, joten sen kylläisyyttä lasketaan. Oranssi ja hiekka säilyvät. */
function calmRed(hex: string): string {
  const rgb = [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16));
  const max = Math.max(...rgb), min = Math.min(...rgb);
  if (max === min || max !== rgb[0]) return hex;
  const fromRed = Math.abs(rgb[1] - rgb[2]) / (max - min) * 60;
  const amount = 0.6 * Math.min(1, Math.max(0, (32 - fromRed) / 16));
  const middle = (max + min) / 2;
  return '#' + rgb.map(v => Math.round(v + (middle - v) * amount).toString(16).padStart(2, '0')).join('');
}

/** Haalentaa värikuvan sävyä kohti mustavalkokuvien harmaata (#808080), joka itse pysyy ennallaan. */
function soften(hex: string): string {
  return '#' + [1, 3, 5].map(i => Math.round(parseInt(hex.slice(i, i + 2), 16) * 0.6 + 128 * 0.4).toString(16).padStart(2, '0')).join('');
}
