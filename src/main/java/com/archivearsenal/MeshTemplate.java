/*
 * The technique used in createSkeleton (assembling a blank mesh of an exact size by merging
 * stock cache models) is adapted from the Art of War plugin
 * (https://github.com/senpir/art-of-war), Copyright (c) 2026, senpir,
 * used under the BSD 2-Clause License. See LICENSE.
 */
package com.archivearsenal;

import java.util.ArrayList;
import java.util.List;
import net.runelite.api.Client;
import net.runelite.api.Model;
import net.runelite.api.ModelData;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

/**
 * A mesh with fixed triangles and colours whose vertices can be re-posed cheaply.
 * The expensive part (assembling the blank mesh) happens once; each {@link #build} only
 * copies vertices and re-lights.
 */
final class MeshTemplate
{
	private static final int BASIC_MODEL = 823;
	private static final int TRANSPARENT_MODEL = 18871;
	private static final int PRIORITY_MODEL = 6733;

	private static final Logger log = LoggerFactory.getLogger(MeshTemplate.class);

	private final Client client;
	private final ModelData base;
	private final int vertexCount;
	private final int[][] faces;
	private final short[] faceColours;
	private final byte[] faceTransparency;
	private final boolean flipFaces;
	private final boolean compatibilityMode;
	private final byte[] priorities;
	private boolean failureLogged;

	private MeshTemplate(Client client, ModelData base, int vertexCount, int[][] faces, short[] faceColours,
		byte[] faceTransparency, boolean flipFaces, boolean compatibilityMode, byte[] priorities)
	{
		this.priorities = priorities;
		this.client = client;
		this.base = base;
		this.vertexCount = vertexCount;
		this.faces = faces;
		this.faceColours = faceColours;
		this.faceTransparency = faceTransparency;
		this.flipFaces = flipFaces;
		this.compatibilityMode = compatibilityMode;
	}

	int getVertexCount()
	{
		return vertexCount;
	}

	/**
	 * @param faces            [face][a, b, c]
	 * @param faceColours      packed Jagex HSL per face
	 * @param faceTransparency 0 (opaque) to 255 per face
	 * @param flipFaces        reverse every triangle's winding
	 * @param compatibilityMode assemble the mesh from scratch on every build (slower, but the
	 *                          exact method Art of War uses)
	 * @return the template, or null if the client could not provide the stock models yet
	 */
	static MeshTemplate create(Client client, int vertexCount, int[][] faces, short[] faceColours,
		byte[] faceTransparency, boolean flipFaces, boolean compatibilityMode)
	{
		return create(client, vertexCount, faces, faceColours, faceTransparency, flipFaces, compatibilityMode, null);
	}

	/**
	 * @param priorities draw priority per face, or null for all equal
	 */
	static MeshTemplate create(Client client, int vertexCount, int[][] faces, short[] faceColours,
		byte[] faceTransparency, boolean flipFaces, boolean compatibilityMode, byte[] priorities)
	{
		ModelData base = assemble(client, vertexCount, faces, faceColours, faceTransparency, flipFaces);

		if (base == null)
		{
			return null;
		}

		return new MeshTemplate(client, base, vertexCount, faces, faceColours, faceTransparency, flipFaces, compatibilityMode,
			priorities);
	}

	/**
	 * A blank mesh of the right size with triangles and colours filled in.
	 */
	private static ModelData assemble(Client client, int vertexCount, int[][] faces, short[] faceColours,
		byte[] faceTransparency, boolean flipFaces)
	{
		int faceCount = faces.length;
		ModelData base = createSkeleton(client, vertexCount, faceCount);

		if (base == null || base.getVerticesCount() != vertexCount || base.getFaceCount() != faceCount)
		{
			return null;
		}

		int[] indices1 = base.getFaceIndices1();
		int[] indices2 = base.getFaceIndices2();
		int[] indices3 = base.getFaceIndices3();
		short[] colours = base.getFaceColors();
		byte[] transparencies = base.getFaceTransparencies();

		if (colours == null || colours.length < faceCount)
		{
			return null;
		}

		for (int i = 0; i < faceCount; i++)
		{
			int[] face = faces[i];

			if (face == null || face.length < 3)
			{
				return null;
			}

			indices1[i] = face[0];
			indices2[i] = flipFaces ? face[2] : face[1];
			indices3[i] = flipFaces ? face[1] : face[2];
			colours[i] = faceColours[i];

			if (transparencies != null && i < transparencies.length)
			{
				transparencies[i] = faceTransparency[i];
			}
		}

		return base;
	}

	/**
	 * Builds a lit model with the given vertex positions.
	 */
	Model build(float[] x, float[] y, float[] z)
	{
		try
		{
			ModelData copy = compatibilityMode
				? assemble(client, vertexCount, faces, faceColours, faceTransparency, flipFaces)
				: base.shallowCopy().cloneVertices();

			if (copy == null)
			{
				return null;
			}

			System.arraycopy(x, 0, copy.getVerticesX(), 0, vertexCount);
			System.arraycopy(y, 0, copy.getVerticesY(), 0, vertexCount);
			System.arraycopy(z, 0, copy.getVerticesZ(), 0, vertexCount);

			Model model = copy.light(64, 850, -30, -30, -50);

			if (model != null)
			{
				// The stock pieces bring their own draw priorities; replace them with ours.
				byte[] modelPriorities = model.getFaceRenderPriorities();

				if (modelPriorities != null)
				{
					if (priorities != null && priorities.length == modelPriorities.length)
					{
						System.arraycopy(priorities, 0, modelPriorities, 0, priorities.length);
					}
					else
					{
						java.util.Arrays.fill(modelPriorities, (byte) 0);
					}
				}
			}

			return model;
		}
		catch (RuntimeException ex)
		{
			if (!failureLogged)
			{
				log.error("Archive Arsenal: building a model failed ({} vertices, {} faces)", vertexCount, faces.length, ex);
				failureLogged = true;
			}

			return null;
		}
	}

	private static ModelData createSkeleton(Client client, int vertexCount, int faceCount)
	{
		int[] pieces = planPieces(faceCount - 3, vertexCount - 3);

		if (pieces == null)
		{
			return null;
		}

		List<ModelData> parts = new ArrayList<>();

		// Two stock pieces give the merged mesh its priority and transparency arrays.
		// Between them they contribute three faces and three vertices.
		ModelData priority = client.loadModelData(PRIORITY_MODEL);

		if (priority == null)
		{
			return null;
		}

		priority.cloneColors().cloneVertices();

		float[] priorityX = priority.getVerticesX();
		float[] priorityY = priority.getVerticesY();
		float[] priorityZ = priority.getVerticesZ();

		priorityX[0] = priorityX[1] = 64;
		priorityY[0] = priorityY[1] = 0;
		priorityZ[0] = priorityZ[1] = -64;

		priorityX[2] = priorityX[3] = -64;
		priorityY[2] = priorityY[3] = 0;
		priorityZ[2] = priorityZ[3] = 64;

		priorityX[4] = priorityX[5] = -64;
		priorityY[4] = priorityY[5] = 0;
		priorityZ[4] = priorityZ[5] = -64;

		parts.add(priority);

		ModelData transparent = client.loadModelData(TRANSPARENT_MODEL);

		if (transparent == null)
		{
			return null;
		}

		transparent.cloneColors().cloneVertices().cloneTransparencies();

		float[] transparentX = transparent.getVerticesX();
		float[] transparentY = transparent.getVerticesY();
		float[] transparentZ = transparent.getVerticesZ();

		transparentX[0] = 64;
		transparentY[0] = 0;
		transparentZ[0] = -64;

		transparentX[1] = -64;
		transparentY[1] = 0;
		transparentZ[1] = 64;

		transparentX[2] = -64;
		transparentY[2] = 0;
		transparentZ[2] = -64;

		parts.add(transparent);

		// Single triangles. How each is shifted decides how many of its vertices merge
		// with its neighbours', and so how many new vertices it adds: three, two or none.
		for (int i = 0; i < pieces[0]; i++)
		{
			ModelData piece = client.loadModelData(BASIC_MODEL);

			if (piece == null)
			{
				return null;
			}

			piece.cloneColors().cloneVertices().translate(i + 1, i + 1, i + 1);
			parts.add(piece);
		}

		for (int i = 0; i < pieces[1]; i++)
		{
			ModelData piece = client.loadModelData(BASIC_MODEL);

			if (piece == null)
			{
				return null;
			}

			piece.cloneColors().cloneVertices().translate((i + 1) * 128, 0, 0);
			parts.add(piece);
		}

		for (int i = 0; i < pieces[2]; i++)
		{
			ModelData piece = client.loadModelData(BASIC_MODEL);

			if (piece == null)
			{
				return null;
			}

			piece.cloneColors().cloneVertices();
			parts.add(piece);
		}

		return client.mergeModels(parts.toArray(new ModelData[0]));
	}

	/**
	 * Works out how many triangles of each kind add up to the wanted face and vertex counts.
	 *
	 * @return {adding three vertices, adding two, adding none}, or null if impossible
	 */
	static int[] planPieces(int faces, int vertices)
	{
		int[] pieces = new int[3];

		while (faces != 0 || vertices != 0)
		{
			if (faces <= 0 || vertices < 0)
			{
				return null;
			}

			if (vertices == faces * 3)
			{
				pieces[0] += faces;
				break;
			}

			if (vertices == faces * 2)
			{
				pieces[1] += faces;
				break;
			}

			if (faces + 2 > vertices)
			{
				int change = faces + 2 - vertices;
				pieces[2] += change;
				faces -= change;
				continue;
			}

			if (vertices % 2 == 0)
			{
				pieces[1]++;
				faces--;
				vertices -= 2;
			}
			else
			{
				pieces[0]++;
				faces--;
				vertices -= 3;
			}
		}

		return pieces;
	}
}
