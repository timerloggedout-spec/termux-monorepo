use std::collections::BTreeSet;
use termux_brain::{
    resolve_strategy_profile, BrainStage, ProfileFallbackReason, ProfileReference,
    ProfileResolution, ProfileResolutionError, ProfileValidationError, ReasoningProfile,
    ThinkingStyle,
};

fn reference(id: &str, version: &str) -> ProfileReference {
    ProfileReference {
        profile_id: id.into(),
        profile_version: version.into(),
    }
}

fn profile(
    id: &str,
    version: &str,
    primary: ThinkingStyle,
    secondary: Vec<ThinkingStyle>,
    task_classes: &[&str],
) -> ReasoningProfile {
    ReasoningProfile {
        reference: reference(id, version),
        primary_style: primary,
        secondary_styles: secondary,
        task_classes: task_classes.iter().map(|value| (*value).into()).collect::<BTreeSet<_>>(),
    }
}

fn catalog() -> Vec<ReasoningProfile> {
    vec![
        profile(
            "systems-deep",
            "v1",
            ThinkingStyle::Systems,
            vec![ThinkingStyle::Analytical, ThinkingStyle::Probabilistic],
            &["architecture", "operations"],
        ),
        profile(
            "baseline",
            "v1",
            ThinkingStyle::Analytical,
            vec![],
            &["*"],
        ),
    ]
}

#[test]
fn exact_registered_profile_resolves_with_typed_strategy_metadata() {
    let requested = reference("systems-deep", "v1");
    let baseline = reference("baseline", "v1");
    let result =
        resolve_strategy_profile(&requested, "architecture", &catalog(), &baseline).unwrap();

    assert_eq!(result.profile.reference, requested);
    assert_eq!(result.metadata.stage, BrainStage::Strategy);
    assert_eq!(result.metadata.resolution, ProfileResolution::Registered);
    assert_eq!(result.metadata.primary_style, ThinkingStyle::Systems);
    assert_eq!(
        result.metadata.secondary_styles,
        vec![ThinkingStyle::Analytical, ThinkingStyle::Probabilistic]
    );
}

#[test]
fn unregistered_profile_version_uses_registered_baseline() {
    let requested = reference("systems-deep", "v2");
    let baseline = reference("baseline", "v1");
    let result =
        resolve_strategy_profile(&requested, "architecture", &catalog(), &baseline).unwrap();

    assert_eq!(result.profile.reference, baseline);
    assert_eq!(
        result.metadata.resolution,
        ProfileResolution::BaselineFallback(ProfileFallbackReason::UnregisteredProfile)
    );
}

#[test]
fn task_class_mismatch_uses_registered_baseline() {
    let requested = reference("systems-deep", "v1");
    let baseline = reference("baseline", "v1");
    let result = resolve_strategy_profile(&requested, "research", &catalog(), &baseline).unwrap();

    assert_eq!(result.profile.reference, baseline);
    assert_eq!(
        result.metadata.resolution,
        ProfileResolution::BaselineFallback(ProfileFallbackReason::TaskClassOutOfScope)
    );
}

#[test]
fn invalid_profile_composition_uses_baseline() {
    let requested = reference("over-composed", "v1");
    let baseline = reference("baseline", "v1");
    let mut profiles = catalog();
    profiles.push(profile(
        "over-composed",
        "v1",
        ThinkingStyle::Systems,
        vec![
            ThinkingStyle::Analytical,
            ThinkingStyle::Probabilistic,
            ThinkingStyle::Critical,
        ],
        &["architecture"],
    ));

    let result =
        resolve_strategy_profile(&requested, "architecture", &profiles, &baseline).unwrap();
    assert_eq!(result.profile.reference, baseline);
    assert_eq!(
        result.metadata.resolution,
        ProfileResolution::BaselineFallback(ProfileFallbackReason::InvalidProfile(
            ProfileValidationError::TooManySecondaryStyles
        ))
    );
}

#[test]
fn duplicate_catalog_reference_is_rejected_deterministically() {
    let mut profiles = catalog();
    profiles.push(profile(
        "baseline",
        "v1",
        ThinkingStyle::Critical,
        vec![],
        &["*"],
    ));

    let result = resolve_strategy_profile(
        &reference("systems-deep", "v1"),
        "architecture",
        &profiles,
        &reference("baseline", "v1"),
    );
    assert_eq!(
        result,
        Err(ProfileResolutionError::DuplicateCatalogReference(
            reference("baseline", "v1")
        ))
    );
}

#[test]
fn invalid_baseline_fails_closed() {
    let requested = reference("systems-deep", "v1");
    let baseline = reference("bad baseline", "v1");
    let profiles = vec![profile(
        "bad baseline",
        "v1",
        ThinkingStyle::Analytical,
        vec![],
        &["*"],
    )];

    let result = resolve_strategy_profile(&requested, "architecture", &profiles, &baseline);
    assert_eq!(
        result,
        Err(ProfileResolutionError::InvalidBaselineProfile(
            ProfileValidationError::InvalidProfileId
        ))
    );
}

#[test]
fn malformed_profile_version_uses_baseline() {
    let requested = reference("malformed-version", "!v1");
    let baseline = reference("baseline", "v1");
    let mut profiles = catalog();
    profiles.push(profile(
        "malformed-version",
        "!v1",
        ThinkingStyle::Critical,
        vec![],
        &["architecture"],
    ));

    let result =
        resolve_strategy_profile(&requested, "architecture", &profiles, &baseline).unwrap();
    assert_eq!(result.profile.reference, baseline);
    assert_eq!(
        result.metadata.resolution,
        ProfileResolution::BaselineFallback(ProfileFallbackReason::InvalidProfile(
            ProfileValidationError::InvalidProfileVersion
        ))
    );
}

#[test]
fn wildcard_baseline_covers_registered_task_classes() {
    let baseline = reference("baseline", "v1");
    let result = resolve_strategy_profile(
        &reference("missing", "v1"),
        "governance",
        &catalog(),
        &baseline,
    )
    .unwrap();

    assert!(matches!(
        result.metadata.resolution,
        ProfileResolution::BaselineFallback(ProfileFallbackReason::UnregisteredProfile)
    ));
    assert_eq!(result.metadata.task_class, "governance");
}
