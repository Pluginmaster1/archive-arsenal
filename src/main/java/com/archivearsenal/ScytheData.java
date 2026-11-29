package com.archivearsenal;

/**
 * A bundled weapon skin (model, idle-effect frames and effect colours), as exported by the
 * modelling scripts.
 * Coordinates are in model space (x, y down, z), in the same frame the motion tracks expect.
 */
class ScytheData
{
	/** The skin's display name. */
	String name;
	/** Vertex positions for frame 0: [vertex][x, y, z]. */
	int[][] vertices;
	/** Triangles: [face][a, b, c]. */
	int[][] faces;
	/** Colours: [index][packed Jagex HSL, transparency 0 (opaque) to 255]. */
	int[][] palette;
	/** Palette index per face. */
	int[] faceColours;
	/** Draw priority per face (optional). Painted-on details draw above the surface under them. */
	int[] priorities;
	/** Length of the looping idle effect, in frames. */
	int frameCount;
	/** Indices of the vertices that move during the idle effect. */
	int[] movingVertices;
	/** Positions of the moving vertices: [frame][moving vertex][x, y, z]. */
	int[][][] frames;
	/** Points on the blade that motes lift off from. */
	int[][] moteSpawns;
	/** The two ends of the line across the blade that the void rip is drawn from. */
	int[] ripInner;
	int[] ripOuter;
	/** Two packed Jagex HSL colours for the motes. */
	int[] moteColours;
	/** How far motes climb per client tick; negative values fall. */
	double moteRise;
	/** Packed Jagex HSL colours for the void rip: aura, rim, core. */
	int[] ripColours;
	/** RGB colours the scythe's own swing trail is tinted with, from one end to the other. */
	int trailStart;
	int trailEnd;
	/** Optional gradient stops for the trail, overriding start and end. */
	int[] trailStops;

	boolean isValid()
	{
		return vertices != null && faces != null && palette != null && faceColours != null
			&& faceColours.length == faces.length
			&& (priorities == null || priorities.length == faces.length)
			&& frameCount > 0 && frames != null && frames.length == frameCount
			&& movingVertices != null && moteSpawns != null && moteSpawns.length > 0
			&& ripInner != null && ripOuter != null
			&& moteColours != null && moteColours.length >= 1
			&& ripColours != null && ripColours.length >= 3;
	}
}
