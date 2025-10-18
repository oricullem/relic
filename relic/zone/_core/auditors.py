def audit_and_update(
    zone: Zone,
    relic_keeper: RelicKeeper,
    confirm_update_fn: Callable[[Sequence[RelicMetadata]], Sequence[bool] | None] | None = None,
    registerables_handler: Callable[[Iterable[str]], bool | None] | None = None,
) -> bool:
    """
    registerables_handler: you can determine the behaviors for the registerable paths, and return
        whether to abort early or not. If no handler, abort.
    Return True if the process should abort early.
    """

    aborting = False

    head_commit_hash = get_git_head_commit_hash()
    audit: ZoneAudit = TraceAssessor(zone, relic_keeper).assess(head_commit_hash)

    registerables, updatables = audit["registerables"], audit["updatables"]

    if confirm_update_fn:
        decision_bools: Sequence[bool] | None = confirm_update_fn(updatables)
        if decision_bools is None:
            aborting = True
        else:
            if len(decision_bools) != len(updatables):
                raise AuditError(
                    zone.zone_site,
                    f"Expected {len(updatables)} boolean results, "
                    f"but got {len(decision_bools)} results from confirm_update_fn",
                )

            filtered_updatables = (
                r for r, keep in zip(updatables, decision_bools, strict=False) if keep
            )
            relic_keeper.update(filtered_updatables)

    if not registerables_handler:
        aborting = True
        return aborting

    decision: bool | None = registerables_handler(str(reg) for reg in registerables)

    aborting = aborting or (True if decision is None else decision)

    return aborting
