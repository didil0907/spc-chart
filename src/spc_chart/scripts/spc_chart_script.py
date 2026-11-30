"""CLI entry point for the spc_chart package."""

import click

from spc_chart.model import compute_xbar_r, load_subgroups, result_to_dataframe


@click.command()
@click.option(
    "--input",
    "input_path",
    type=click.Path(exists=True, dir_okay=False),
    required=True,
    help="Path to the input subgroup CSV file.",
)
@click.option(
    "--output",
    "output_path",
    type=click.Path(dir_okay=False),
    required=True,
    help="Path to write the computed SPC results CSV.",
)
@click.version_option()
def spc_chart_cli(input_path: str, output_path: str) -> None:
    """Compute X-Bar and R control chart limits and alarms from a CSV file."""
    try:
        df = load_subgroups(input_path)
        result = compute_xbar_r(df)
        out_df = result_to_dataframe(result)
        out_df.to_csv(output_path, index=False)
    except ValueError as exc:
        raise click.ClickException(str(exc)) from exc

    click.echo(f"Wrote {len(out_df)} subgroup results to {output_path}")
