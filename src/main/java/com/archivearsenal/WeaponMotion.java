package com.archivearsenal;

import java.util.Arrays;

/**
 * Which animations a weapon is shown in, and where it sits for each of their frames.
 * Rows are {side, forward, height, yaw, pitch, roll}, as in {@link ScytheMotion}.
 */
final class WeaponMotion
{
	final int idleAnimation;
	final int walkAnimation;
	final int runAnimation;
	final int attackAnimation;
	final int defendAnimation;
	final int[][] idle;
	final int[][] walk;
	final int[][] run;
	final int[][] defend;

	// Either one row per attack frame, or keyframes over the attack's length (0 to 1) that are
	// spread over the real frames once their lengths are known.
	private final int[][] attack;
	private final double[] attackTimes;
	private final int[][] attackKeys;

	private int[][] resolvedAttack;
	private int[] resolvedFor;

	private WeaponMotion(int idleAnimation, int walkAnimation, int runAnimation, int attackAnimation, int defendAnimation,
		int[][] idle, int[][] walk, int[][] run, int[][] defend, int[][] attack, double[] attackTimes, int[][] attackKeys)
	{
		this.idleAnimation = idleAnimation;
		this.walkAnimation = walkAnimation;
		this.runAnimation = runAnimation;
		this.attackAnimation = attackAnimation;
		this.defendAnimation = defendAnimation;
		this.idle = idle;
		this.walk = walk;
		this.run = run;
		this.defend = defend;
		this.attack = attack;
		this.attackTimes = attackTimes;
		this.attackKeys = attackKeys;
	}

	/**
	 * The attack track with one row per frame of the attack animation.
	 *
	 * @param frameLengths the attack animation's frame lengths, or null if unknown
	 */
	int[][] attackFrames(int[] frameLengths)
	{
		if (attackTimes == null)
		{
			return attack;
		}

		int[] lengths = frameLengths != null && frameLengths.length > 0 ? frameLengths : evenFrames(20);

		if (resolvedAttack != null && Arrays.equals(resolvedFor, lengths))
		{
			return resolvedAttack;
		}

		long total = 0;

		for (int length : lengths)
		{
			total += Math.max(1, length);
		}

		int[][] rows = new int[lengths.length][];
		long elapsed = 0;

		for (int i = 0; i < lengths.length; i++)
		{
			rows[i] = sample(elapsed / (double) total);
			elapsed += Math.max(1, lengths[i]);
		}

		resolvedAttack = rows;
		resolvedFor = lengths.clone();
		return rows;
	}

	private int[] sample(double t)
	{
		int k = 0;

		while (k < attackTimes.length - 2 && t > attackTimes[k + 1])
		{
			k++;
		}

		double span = attackTimes[k + 1] - attackTimes[k];
		double f = span <= 0 ? 0 : Math.max(0.0, Math.min(1.0, (t - attackTimes[k]) / span));
		double[] row = ScytheMotion.lerp(attackKeys[k], attackKeys[k + 1], f);
		int[] out = new int[6];

		for (int i = 0; i < 6; i++)
		{
			out[i] = (int) Math.round(row[i]);
		}

		return out;
	}

	private static int[] evenFrames(int count)
	{
		int[] lengths = new int[count];
		Arrays.fill(lengths, 1);
		return lengths;
	}

	static final WeaponMotion SCYTHE = new WeaponMotion(
		ScytheMotion.IDLE_ANIMATION, ScytheMotion.WALK_ANIMATION, ScytheMotion.RUN_ANIMATION,
		ScytheMotion.ATTACK_ANIMATION, ScytheMotion.DEFEND_ANIMATION,
		ScytheMotion.IDLE, ScytheMotion.WALK, ScytheMotion.RUN, ScytheMotion.DEFEND, ScytheMotion.ATTACK, null, null);
}
