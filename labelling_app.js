// Labelling app for the Kano River Irrigation Project (Earth Engine Code Editor).
// It draws random points (you do not choose them), shows them one at a time with
// three kinds of evidence, and records your decision: Irrigated, Not irrigated or Unsure.
// Paste into a new Code Editor script and press Run. Labels are kept only while the
// script is open, so press "Export labels" before closing (or every 50 points).

var aoi = ee.Geometry.Rectangle([8.25, 11.45, 8.65, 11.85]);
var N_PER_STRATUM = 150;   // 150 likely-irrigated + 150 other = 300 points to look at
var SEED = 2027;           // change the seed to get a different random set
var RESUME_ASSET = null;   // to continue later, put the path of your last exported asset here, in quotes

// ---- Sentinel-2, clouds masked with Cloud Score+ ----
var csPlus = ee.ImageCollection('GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED');
var s2 = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
  .filterBounds(aoi)
  .filterDate('2022-11-01', '2024-01-01')
  .linkCollection(csPlus, ['cs_cdf'])
  .map(function (img) { return img.updateMask(img.select('cs_cdf').gte(0.6)); });
var ndvi = s2.map(function (img) {
  return ee.Image(img.normalizedDifference(['B8', 'B4']).rename('NDVI')
    .copyProperties(img, ['system:time_start']));
});

// ---- Random points, stratified so that enough of them are irrigated ----
// Stratum 1 = some greenness between mid-December and mid-April; stratum 0 = the rest.
// The stratum is only used to draw the points; you label every point from the evidence.
var dryMax = ndvi.filterDate('2022-12-15', '2023-04-15').max();
var strata = dryMax.gt(0.35).rename('stratum').unmask(0).clip(aoi);
var sample = strata.stratifiedSample({
  numPoints: N_PER_STRATUM, classBand: 'stratum', region: aoi,
  scale: 10, seed: SEED, geometries: true, tileScale: 4
});

// ---- Evidence layers ----
var febRGB = s2.filterDate('2023-02-01', '2023-03-01').median().clip(aoi);
var augRGB = s2.filterDate('2023-08-15', '2023-09-15').median().clip(aoi);
Map.setOptions('SATELLITE');
Map.addLayer(augRGB, {bands: ['B4', 'B3', 'B2'], min: 0, max: 2500}, 'True colour, late Aug-mid Sep 2023', false);
Map.addLayer(febRGB, {bands: ['B4', 'B3', 'B2'], min: 0, max: 2500}, 'True colour, February 2023 (dry season)');

// ---- Side panel ----
var panel = ui.Panel({style: {width: '440px'}});
ui.root.add(panel);
var points = [], labels = [], current = 0, marker = null;

function decide(value) {
  labels[current] = value;
  if (current < points.length - 1) { show(current + 1); } else { show(current); }
}

function show(i) {
  current = i;
  var f = points[i];
  var pt = ee.Geometry.Point(f.geometry.coordinates);
  if (marker) { Map.layers().remove(marker); }
  marker = ui.Map.Layer(pt, {color: 'FF0000'}, 'Current point');
  Map.layers().add(marker);
  Map.centerObject(pt, 16);
  var done = labels.filter(function (x) { return x !== undefined; }).length;
  panel.clear();
  panel.add(ui.Label('Point ' + (i + 1) + ' of ' + points.length + '   (' + done + ' labelled)',
    {fontWeight: 'bold'}));
  panel.add(ui.Label('Lon ' + f.geometry.coordinates[0].toFixed(5) +
    ', Lat ' + f.geometry.coordinates[1].toFixed(5)));
  panel.add(ui.Label('Current label: ' + (labels[i] === undefined ? 'none' :
    ['Irrigated', 'Not irrigated'][labels[i]] || 'Unsure')));
  panel.add(ui.Chart.image.series(ndvi, pt, ee.Reducer.mean(), 10).setOptions({
    title: 'NDVI at this point, Nov 2022 - Dec 2023',
    vAxis: {viewWindow: {min: 0, max: 0.9}}, lineWidth: 1, pointSize: 3, legend: {position: 'none'}
  }));
  panel.add(ui.Label('Irrigated: a crop cycle that peaks above about 0.5 between mid-December and April, ' +
    'AND a crop or field pattern in the February image or dated high-resolution imagery.'));
  panel.add(ui.Label('Not irrigated: NDVI stays low from mid-December to April, ' +
    'AND bare, fallow, savanna, trees, buildings or water in the February image.'));
  panel.add(ui.Label('Unsure: the two kinds of evidence disagree, the point is on a field edge, or clouds hide it.'));
  panel.add(ui.Panel([
    ui.Button('Irrigated', function () { decide(0); }),
    ui.Button('Not irrigated', function () { decide(1); }),
    ui.Button('Unsure', function () { decide(9); })
  ], ui.Panel.Layout.flow('horizontal')));
  panel.add(ui.Panel([
    ui.Button('< Back', function () { if (current > 0) { show(current - 1); } }),
    ui.Button('Skip >', function () { if (current < points.length - 1) { show(current + 1); } }),
    ui.Button('Export labels', exportLabels)
  ], ui.Panel.Layout.flow('horizontal')));
}

function exportLabels() {
  var feats = points.map(function (f, i) {
    return ee.Feature(ee.Geometry.Point(f.geometry.coordinates), {
      id: i, stratum: f.properties.stratum,
      'class': labels[i] === undefined ? -1 : labels[i]   // -1 = not looked at yet
    });
  });
  var fc = ee.FeatureCollection(feats);
  var stamp = String(Date.now());
  Export.table.toDrive({collection: fc, description: 'krip_labels_random_2023_' + stamp, fileFormat: 'CSV'});
  Export.table.toAsset({collection: fc, description: 'krip_labels_random_2023_asset_' + stamp,
    assetId: 'projects/kano-river-irrigation-project/assets/krip_labels_random_2023_' + stamp});
  print('Export tasks created (' + stamp + '): open the Tasks tab and press Run on both. ' +
    'To resume later, set RESUME_ASSET to projects/kano-river-irrigation-project/assets/krip_labels_random_2023_' + stamp);
}

panel.add(ui.Label('Loading random points...'));
sample.evaluate(function (fc) {
  points = fc.features;
  // Shuffle (always in the same order for the same SEED) so the two strata are mixed
  var r = SEED;
  function rand() { r = (r * 16807) % 2147483647; return (r - 1) / 2147483646; }
  for (var k = points.length - 1; k > 0; k--) {
    var j = Math.floor(rand() * (k + 1)); var t = points[k]; points[k] = points[j]; points[j] = t;
  }
  if (!RESUME_ASSET) { show(0); return; }
  ee.FeatureCollection(RESUME_ASSET).evaluate(function (prev) {
    prev.features.forEach(function (p) {
      if (p.properties['class'] !== -1) { labels[p.properties.id] = p.properties['class']; }
    });
    var first = 0;
    while (first < points.length - 1 && labels[first] !== undefined) { first++; }
    show(first);
  });
});
