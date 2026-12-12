## Loads a procibattle map (.json written by `python -m procibattle export`)
## into TileMapLayer nodes, one per terrain layer, under `target`.
## Usage:  ProcibattleMap.build(self, "res://maps/temperate.json", preload("res://tiles/terrain_topdown.tres"))
class_name ProcibattleMap
extends RefCounted

const COLUMNS := 18

static func build(target: Node, json_path: String, tileset: TileSet) -> Dictionary:
	var text := FileAccess.get_file_as_string(json_path)
	var data: Dictionary = JSON.parse_string(text)
	for layer in data["layers"]:
		var tml := TileMapLayer.new()
		tml.name = String(layer["terrain"])
		tml.tile_set = tileset
		var rows: Array = layer["data"]
		for y in rows.size():
			var row: Array = rows[y]
			for x in row.size():
				var id := int(row[x])
				if id >= 0:
					tml.set_cell(Vector2i(x, y), 0, Vector2i(id % COLUMNS, id / COLUMNS))
		target.add_child(tml)
	return data

## Pixel position (in TileMapLayer space) of a map cell coordinate such as an object's x, y.
static func cell_to_local(layer: TileMapLayer, x: float, y: float) -> Vector2:
	var base := layer.map_to_local(Vector2i(int(floor(x)), int(floor(y))))
	return base
