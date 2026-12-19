//! Pure, provider-neutral resolution of registered TSO reasoning profiles.
//!
//! This adapter returns metadata for the Brain Strategy stage. Its execution
//! surface is limited to in-memory resolution and typed metadata construction.

use std::collections::BTreeSet;

use super::BrainStage;

/// Stable style identifiers shared with the TSO tournament schema.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub enum ThinkingStyle {
    FirstPrinciples,
    Analytical,
    Systems,
    Lateral,
    Critical,
    Divergent,
    Convergent,
    Probabilistic,
    Analogical,
    Metacognitive,
}

impl ThinkingStyle {
    pub const fn id(self) -> &'static str {
        match self {
            Self::FirstPrinciples => "first_principles",
            Self::Analytical => "analytical",
            Self::Systems => "systems",
            Self::Lateral => "lateral",
            Self::Critical => "critical",
            Self::Divergent => "divergent",
            Self::Convergent => "convergent",
            Self::Probabilistic => "probabilistic",
            Self::Analogical => "analogical",
            Self::Metacognitive => "metacognitive",
        }
    }
}

/// Exact immutable profile identity. ID and version are matched together.
#[derive(Debug, Clone, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub struct ProfileReference {
    pub profile_id: String,
    pub profile_version: String,
}

/// A registered, bounded composition of reasoning styles.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ReasoningProfile {
    pub reference: ProfileReference,
    pub primary_style: ThinkingStyle,
    pub secondary_styles: Vec<ThinkingStyle>,
    /// An explicit "*" entry makes a profile task-class agnostic.
    pub task_classes: BTreeSet<String>,
}

impl ReasoningProfile {
    fn validate(&self) -> Result<(), ProfileValidationError> {
        if self.reference.profile_id.is_empty() {
            return Err(ProfileValidationError::EmptyProfileId);
        }
        if !valid_identifier(&self.reference.profile_id) {
            return Err(ProfileValidationError::InvalidProfileId);
        }
        if self.reference.profile_version.is_empty() {
            return Err(ProfileValidationError::EmptyProfileVersion);
        }
        if !valid_version(&self.reference.profile_version) {
            return Err(ProfileValidationError::InvalidProfileVersion);
        }
        if self.secondary_styles.len() > 2 {
            return Err(ProfileValidationError::TooManySecondaryStyles);
        }

        let mut styles = BTreeSet::new();
        styles.insert(self.primary_style);
        for style in &self.secondary_styles {
            if !styles.insert(*style) {
                return Err(ProfileValidationError::DuplicateStyle);
            }
        }

        if self.task_classes.is_empty() {
            return Err(ProfileValidationError::EmptyTaskClasses);
        }
        if self.task_classes.contains("*") && self.task_classes.len() > 1 {
            return Err(ProfileValidationError::WildcardTaskClassCombined);
        }
        if self
            .task_classes
            .iter()
            .any(|task_class| task_class != "*" && !valid_identifier(task_class))
        {
            return Err(ProfileValidationError::InvalidTaskClass);
        }
        Ok(())
    }

    fn supports(&self, task_class: &str) -> bool {
        self.task_classes.contains("*") || self.task_classes.contains(task_class)
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum ProfileValidationError {
    EmptyProfileId,
    InvalidProfileId,
    EmptyProfileVersion,
    InvalidProfileVersion,
    TooManySecondaryStyles,
    DuplicateStyle,
    EmptyTaskClasses,
    InvalidTaskClass,
    WildcardTaskClassCombined,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum ProfileFallbackReason {
    UnregisteredProfile,
    TaskClassOutOfScope,
    InvalidProfile(ProfileValidationError),
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum ProfileResolution {
    Registered,
    BaselineFallback(ProfileFallbackReason),
}

/// Metadata attached by the Strategy-stage adapter; it contains identifiers
/// and treatment selection only; prompt, completion, and hidden-trace content stays outside this type.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct StrategyStageMetadata {
    pub stage: BrainStage,
    pub requested_profile: ProfileReference,
    pub resolved_profile: ProfileReference,
    pub task_class: String,
    pub resolution: ProfileResolution,
    pub primary_style: ThinkingStyle,
    pub secondary_styles: Vec<ThinkingStyle>,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct StrategyProfileSelection {
    pub profile: ReasoningProfile,
    pub metadata: StrategyStageMetadata,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum ProfileResolutionError {
    InvalidTaskClass,
    DuplicateCatalogReference(ProfileReference),
    BaselineProfileUnregistered(ProfileReference),
    InvalidBaselineProfile(ProfileValidationError),
    BaselineTaskClassOutOfScope,
}

/// Resolve a requested profile against an immutable caller-supplied registry.
///
/// Unknown versions, invalid compositions, and task-class mismatches select
/// the exact registered baseline profile. Invalid baseline configuration
/// returns an error so callers can preserve a fail-closed deterministic state.
pub fn resolve_strategy_profile(
    requested: &ProfileReference,
    task_class: &str,
    catalog: &[ReasoningProfile],
    baseline: &ProfileReference,
) -> Result<StrategyProfileSelection, ProfileResolutionError> {
    if !valid_identifier(task_class) {
        return Err(ProfileResolutionError::InvalidTaskClass);
    }

    let mut references = BTreeSet::new();
    for profile in catalog {
        if !references.insert(profile.reference.clone()) {
            return Err(ProfileResolutionError::DuplicateCatalogReference(
                profile.reference.clone(),
            ));
        }
    }

    let baseline_profile = catalog
        .iter()
        .find(|profile| &profile.reference == baseline)
        .ok_or_else(|| ProfileResolutionError::BaselineProfileUnregistered(
            baseline.clone(),
        ))?;
    baseline_profile
        .validate()
        .map_err(ProfileResolutionError::InvalidBaselineProfile)?;
    if !baseline_profile.supports(task_class) {
        return Err(ProfileResolutionError::BaselineTaskClassOutOfScope);
    }

    let requested_profile = catalog
        .iter()
        .find(|profile| &profile.reference == requested);
    let fallback_reason = match requested_profile {
        None => Some(ProfileFallbackReason::UnregisteredProfile),
        Some(profile) => match profile.validate() {
            Err(error) => Some(ProfileFallbackReason::InvalidProfile(error)),
            Ok(()) if !profile.supports(task_class) => {
                Some(ProfileFallbackReason::TaskClassOutOfScope)
            }
            Ok(()) => None,
        },
    };

    let (selected, resolution) = match fallback_reason {
        Some(reason) => (
            baseline_profile,
            ProfileResolution::BaselineFallback(reason),
        ),
        None => match requested_profile {
            Some(profile) => (profile, ProfileResolution::Registered),
            None => (
                baseline_profile,
                ProfileResolution::BaselineFallback(
                    ProfileFallbackReason::UnregisteredProfile,
                ),
            ),
        },
    };

    let profile = selected.clone();
    let metadata = StrategyStageMetadata {
        stage: BrainStage::Strategy,
        requested_profile: requested.clone(),
        resolved_profile: profile.reference.clone(),
        task_class: task_class.to_owned(),
        resolution,
        primary_style: profile.primary_style,
        secondary_styles: profile.secondary_styles.clone(),
    };

    Ok(StrategyProfileSelection { profile, metadata })
}

fn valid_identifier(value: &str) -> bool {
    let mut chars = value.chars();
    matches!(chars.next(), Some('a'..='z'))
        && chars.all(|ch| ch.is_ascii_lowercase() || ch.is_ascii_digit() || ch == '_' || ch == '-')
}

fn valid_version(value: &str) -> bool {
    let mut chars = value.chars();
    matches!(chars.next(), Some(ch) if ch.is_ascii_alphanumeric())
        && chars.all(|ch| ch.is_ascii_alphanumeric() || matches!(ch, '.' | '-' | '+' | '_'))
}
