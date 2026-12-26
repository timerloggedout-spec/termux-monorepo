//! Cargo facade for the repository-root brain.rs source of truth.

#[path = "../../brain.rs"]
mod shared_brain;

pub use shared_brain::*;

pub mod strategy_profiles;
pub use strategy_profiles::{
    resolve_strategy_profile, ProfileFallbackReason, ProfileReference, ProfileResolution,
    ProfileResolutionError, ProfileValidationError, ReasoningProfile, StrategyProfileSelection,
    StrategyStageMetadata, ThinkingStyle,
};

pub mod extensions;
pub use extensions::{
    invoke_extension, BrainExtension, ExtensionContext, ExtensionContractError,
    ExtensionDescriptor, ExtensionInvocationError, BRAIN_EXTENSION_CONTRACT_VERSION,
};
