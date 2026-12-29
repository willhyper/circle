#!/usr/bin/env python3
"""Write the iPhone and Mac Xcode projects. The projects are the source of truth after generation."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def pbx_id(n: int) -> str:
    return f"{n:024X}"


def write_ios() -> None:
    # Stable ids so the project stays reviewable.
    ids = {name: pbx_id(i + 1) for i, name in enumerate([
        "project", "target", "sources", "resources", "frameworks",
        "project_configs", "target_configs",
        "project_debug", "project_release", "target_debug", "target_release",
        "main_group", "circle_group", "shared_group", "products",
        "app_ref",
        "swift_app", "swift_content", "swift_model",
        "swift_protocol", "swift_radio", "swift_reasoner", "swift_store",
        "assets", "plist",
        "build_app", "build_content", "build_model",
        "build_protocol", "build_radio", "build_reasoner", "build_store",
        "build_assets",
        "corebluetooth", "build_corebluetooth",
    ])}
    text = f"""// !$*UTF8*$!
{{
	archiveVersion = 1;
	classes = {{
	}};
	objectVersion = 56;
	objects = {{

/* Begin PBXBuildFile section */
		{ids['build_app']} /* CircleApp.swift in Sources */ = {{isa = PBXBuildFile; fileRef = {ids['swift_app']} /* CircleApp.swift */; }};
		{ids['build_content']} /* ContentView.swift in Sources */ = {{isa = PBXBuildFile; fileRef = {ids['swift_content']} /* ContentView.swift */; }};
		{ids['build_model']} /* PhoneCircleModel.swift in Sources */ = {{isa = PBXBuildFile; fileRef = {ids['swift_model']} /* PhoneCircleModel.swift */; }};
		{ids['build_protocol']} /* CircleProtocol.swift in Sources */ = {{isa = PBXBuildFile; fileRef = {ids['swift_protocol']} /* CircleProtocol.swift */; }};
		{ids['build_radio']} /* CircleRadio.swift in Sources */ = {{isa = PBXBuildFile; fileRef = {ids['swift_radio']} /* CircleRadio.swift */; }};
		{ids['build_reasoner']} /* CircleReasoner.swift in Sources */ = {{isa = PBXBuildFile; fileRef = {ids['swift_reasoner']} /* CircleReasoner.swift */; }};
		{ids['build_store']} /* CircleStore.swift in Sources */ = {{isa = PBXBuildFile; fileRef = {ids['swift_store']} /* CircleStore.swift */; }};
		{ids['build_assets']} /* Assets.xcassets in Resources */ = {{isa = PBXBuildFile; fileRef = {ids['assets']} /* Assets.xcassets */; }};
		{ids['build_corebluetooth']} /* CoreBluetooth.framework in Frameworks */ = {{isa = PBXBuildFile; fileRef = {ids['corebluetooth']} /* CoreBluetooth.framework */; }};
/* End PBXBuildFile section */

/* Begin PBXFileReference section */
		{ids['app_ref']} /* Circle.app */ = {{isa = PBXFileReference; explicitFileType = wrapper.application; includeInIndex = 0; path = Circle.app; sourceTree = BUILT_PRODUCTS_DIR; }};
		{ids['swift_app']} /* CircleApp.swift */ = {{isa = PBXFileReference; lastKnownFileType = sourcecode.swift; path = CircleApp.swift; sourceTree = "<group>"; }};
		{ids['swift_content']} /* ContentView.swift */ = {{isa = PBXFileReference; lastKnownFileType = sourcecode.swift; path = ContentView.swift; sourceTree = "<group>"; }};
		{ids['swift_model']} /* PhoneCircleModel.swift */ = {{isa = PBXFileReference; lastKnownFileType = sourcecode.swift; path = PhoneCircleModel.swift; sourceTree = "<group>"; }};
		{ids['plist']} /* Info.plist */ = {{isa = PBXFileReference; lastKnownFileType = text.plist.xml; path = Info.plist; sourceTree = "<group>"; }};
		{ids['assets']} /* Assets.xcassets */ = {{isa = PBXFileReference; lastKnownFileType = folder.assetcatalog; path = Assets.xcassets; sourceTree = "<group>"; }};
		{ids['swift_protocol']} /* CircleProtocol.swift */ = {{isa = PBXFileReference; lastKnownFileType = sourcecode.swift; name = CircleProtocol.swift; path = ../apple/shared/CircleProtocol.swift; sourceTree = SOURCE_ROOT; }};
		{ids['swift_radio']} /* CircleRadio.swift */ = {{isa = PBXFileReference; lastKnownFileType = sourcecode.swift; name = CircleRadio.swift; path = ../apple/shared/CircleRadio.swift; sourceTree = SOURCE_ROOT; }};
		{ids['swift_reasoner']} /* CircleReasoner.swift */ = {{isa = PBXFileReference; lastKnownFileType = sourcecode.swift; name = CircleReasoner.swift; path = ../apple/shared/CircleReasoner.swift; sourceTree = SOURCE_ROOT; }};
		{ids['swift_store']} /* CircleStore.swift */ = {{isa = PBXFileReference; lastKnownFileType = sourcecode.swift; name = CircleStore.swift; path = ../apple/shared/CircleStore.swift; sourceTree = SOURCE_ROOT; }};
		{ids['corebluetooth']} /* CoreBluetooth.framework */ = {{isa = PBXFileReference; lastKnownFileType = wrapper.framework; name = CoreBluetooth.framework; path = System/Library/Frameworks/CoreBluetooth.framework; sourceTree = SDKROOT; }};
/* End PBXFileReference section */

/* Begin PBXFrameworksBuildPhase section */
		{ids['frameworks']} /* Frameworks */ = {{
			isa = PBXFrameworksBuildPhase;
			buildActionMask = 2147483647;
			files = (
				{ids['build_corebluetooth']} /* CoreBluetooth.framework in Frameworks */,
			);
			runOnlyForDeploymentPostprocessing = 0;
		}};
/* End PBXFrameworksBuildPhase section */

/* Begin PBXGroup section */
		{ids['main_group']} = {{
			isa = PBXGroup;
			children = (
				{ids['circle_group']} /* Circle */,
				{ids['shared_group']} /* Shared */,
				{ids['products']} /* Products */,
			);
			sourceTree = "<group>";
		}};
		{ids['circle_group']} /* Circle */ = {{
			isa = PBXGroup;
			children = (
				{ids['swift_app']} /* CircleApp.swift */,
				{ids['swift_content']} /* ContentView.swift */,
				{ids['swift_model']} /* PhoneCircleModel.swift */,
				{ids['plist']} /* Info.plist */,
				{ids['assets']} /* Assets.xcassets */,
			);
			path = Circle;
			sourceTree = "<group>";
		}};
		{ids['shared_group']} /* Shared */ = {{
			isa = PBXGroup;
			children = (
				{ids['swift_protocol']} /* CircleProtocol.swift */,
				{ids['swift_radio']} /* CircleRadio.swift */,
				{ids['swift_reasoner']} /* CircleReasoner.swift */,
				{ids['swift_store']} /* CircleStore.swift */,
			);
			name = Shared;
			sourceTree = "<group>";
		}};
		{ids['products']} /* Products */ = {{
			isa = PBXGroup;
			children = (
				{ids['app_ref']} /* Circle.app */,
			);
			name = Products;
			sourceTree = "<group>";
		}};
/* End PBXGroup section */

/* Begin PBXNativeTarget section */
		{ids['target']} /* Circle */ = {{
			isa = PBXNativeTarget;
			buildConfigurationList = {ids['target_configs']} /* Build configuration list for PBXNativeTarget "Circle" */;
			buildPhases = (
				{ids['sources']} /* Sources */,
				{ids['frameworks']} /* Frameworks */,
				{ids['resources']} /* Resources */,
			);
			buildRules = (
			);
			dependencies = (
			);
			name = Circle;
			productName = Circle;
			productReference = {ids['app_ref']} /* Circle.app */;
			productType = "com.apple.product-type.application";
		}};
/* End PBXNativeTarget section */

/* Begin PBXProject section */
		{ids['project']} /* Project object */ = {{
			isa = PBXProject;
			attributes = {{
				BuildIndependentTargetsInParallel = 1;
				LastSwiftUpdateCheck = 1600;
				LastUpgradeCheck = 1600;
			}};
			buildConfigurationList = {ids['project_configs']} /* Build configuration list for PBXProject "Circle" */;
			compatibilityVersion = "Xcode 14.0";
			developmentRegion = en;
			hasScannedForEncodings = 0;
			knownRegions = (
				en,
				Base,
			);
			mainGroup = {ids['main_group']};
			productRefGroup = {ids['products']} /* Products */;
			projectDirPath = "";
			projectRoot = "";
			targets = (
				{ids['target']} /* Circle */,
			);
		}};
/* End PBXProject section */

/* Begin PBXResourcesBuildPhase section */
		{ids['resources']} /* Resources */ = {{
			isa = PBXResourcesBuildPhase;
			buildActionMask = 2147483647;
			files = (
				{ids['build_assets']} /* Assets.xcassets in Resources */,
			);
			runOnlyForDeploymentPostprocessing = 0;
		}};
/* End PBXResourcesBuildPhase section */

/* Begin PBXSourcesBuildPhase section */
		{ids['sources']} /* Sources */ = {{
			isa = PBXSourcesBuildPhase;
			buildActionMask = 2147483647;
			files = (
				{ids['build_app']} /* CircleApp.swift in Sources */,
				{ids['build_content']} /* ContentView.swift in Sources */,
				{ids['build_model']} /* PhoneCircleModel.swift in Sources */,
				{ids['build_protocol']} /* CircleProtocol.swift in Sources */,
				{ids['build_radio']} /* CircleRadio.swift in Sources */,
				{ids['build_reasoner']} /* CircleReasoner.swift in Sources */,
				{ids['build_store']} /* CircleStore.swift in Sources */,
			);
			runOnlyForDeploymentPostprocessing = 0;
		}};
/* End PBXSourcesBuildPhase section */

/* Begin XCBuildConfiguration section */
		{ids['project_debug']} /* Debug */ = {{
			isa = XCBuildConfiguration;
			buildSettings = {{
				ALWAYS_SEARCH_USER_PATHS = NO;
				CLANG_ENABLE_MODULES = YES;
				COPY_PHASE_STRIP = NO;
				DEBUG_INFORMATION_FORMAT = dwarf;
				ENABLE_TESTABILITY = YES;
				IPHONEOS_DEPLOYMENT_TARGET = 17.0;
				ONLY_ACTIVE_ARCH = YES;
				SDKROOT = iphoneos;
				SWIFT_ACTIVE_COMPILATION_CONDITIONS = DEBUG;
				SWIFT_OPTIMIZATION_LEVEL = "-Onone";
				SWIFT_VERSION = 5.0;
			}};
			name = Debug;
		}};
		{ids['project_release']} /* Release */ = {{
			isa = XCBuildConfiguration;
			buildSettings = {{
				ALWAYS_SEARCH_USER_PATHS = NO;
				CLANG_ENABLE_MODULES = YES;
				COPY_PHASE_STRIP = NO;
				DEBUG_INFORMATION_FORMAT = "dwarf-with-dsym";
				IPHONEOS_DEPLOYMENT_TARGET = 17.0;
				SDKROOT = iphoneos;
				SWIFT_COMPILATION_MODE = wholemodule;
				SWIFT_VERSION = 5.0;
			}};
			name = Release;
		}};
		{ids['target_debug']} /* Debug */ = {{
			isa = XCBuildConfiguration;
			buildSettings = {{
				ASSETCATALOG_COMPILER_APPICON_NAME = AppIcon;
				CODE_SIGN_STYLE = Automatic;
				CURRENT_PROJECT_VERSION = 1;
				GENERATE_INFOPLIST_FILE = NO;
				INFOPLIST_FILE = Circle/Info.plist;
				LD_RUNPATH_SEARCH_PATHS = "$(inherited) @executable_path/Frameworks";
				MARKETING_VERSION = 0.1;
				PRODUCT_BUNDLE_IDENTIFIER = app.circle.iphone;
				PRODUCT_NAME = "$(TARGET_NAME)";
				SUPPORTED_PLATFORMS = "iphoneos iphonesimulator";
				SUPPORTS_MACCATALYST = NO;
				SWIFT_EMIT_LOC_STRINGS = YES;
				TARGETED_DEVICE_FAMILY = 1;
			}};
			name = Debug;
		}};
		{ids['target_release']} /* Release */ = {{
			isa = XCBuildConfiguration;
			buildSettings = {{
				ASSETCATALOG_COMPILER_APPICON_NAME = AppIcon;
				CODE_SIGN_STYLE = Automatic;
				CURRENT_PROJECT_VERSION = 1;
				GENERATE_INFOPLIST_FILE = NO;
				INFOPLIST_FILE = Circle/Info.plist;
				LD_RUNPATH_SEARCH_PATHS = "$(inherited) @executable_path/Frameworks";
				MARKETING_VERSION = 0.1;
				PRODUCT_BUNDLE_IDENTIFIER = app.circle.iphone;
				PRODUCT_NAME = "$(TARGET_NAME)";
				SUPPORTED_PLATFORMS = "iphoneos iphonesimulator";
				SUPPORTS_MACCATALYST = NO;
				SWIFT_EMIT_LOC_STRINGS = YES;
				TARGETED_DEVICE_FAMILY = 1;
			}};
			name = Release;
		}};
/* End XCBuildConfiguration section */

/* Begin XCConfigurationList section */
		{ids['project_configs']} /* Build configuration list for PBXProject "Circle" */ = {{
			isa = XCConfigurationList;
			buildConfigurations = (
				{ids['project_debug']} /* Debug */,
				{ids['project_release']} /* Release */,
			);
			defaultConfigurationIsVisible = 0;
			defaultConfigurationName = Release;
		}};
		{ids['target_configs']} /* Build configuration list for PBXNativeTarget "Circle" */ = {{
			isa = XCConfigurationList;
			buildConfigurations = (
				{ids['target_debug']} /* Debug */,
				{ids['target_release']} /* Release */,
			);
			defaultConfigurationIsVisible = 0;
			defaultConfigurationName = Release;
		}};
/* End XCConfigurationList section */
	}};
	rootObject = {ids['project']} /* Project object */;
}}
"""
    path = ROOT / "ios" / "Circle.xcodeproj" / "project.pbxproj"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    print(path)


def write_mac() -> None:
    ids = {name: pbx_id(i + 101) for i, name in enumerate([
        "project", "target", "sources", "resources", "frameworks",
        "project_configs", "target_configs",
        "project_debug", "project_release", "target_debug", "target_release",
        "main_group", "app_group", "shared_group", "products",
        "app_ref",
        "swift_app", "swift_content",
        "swift_protocol", "swift_radio", "swift_reasoner", "swift_store",
        "assets", "plist",
        "build_app", "build_content",
        "build_protocol", "build_radio", "build_reasoner", "build_store",
        "build_assets",
        "corebluetooth", "build_corebluetooth",
    ])}
    text = f"""// !$*UTF8*$!
{{
	archiveVersion = 1;
	classes = {{
	}};
	objectVersion = 56;
	objects = {{

/* Begin PBXBuildFile section */
		{ids['build_app']} /* CircleMacApp.swift in Sources */ = {{isa = PBXBuildFile; fileRef = {ids['swift_app']} /* CircleMacApp.swift */; }};
		{ids['build_content']} /* MacContentView.swift in Sources */ = {{isa = PBXBuildFile; fileRef = {ids['swift_content']} /* MacContentView.swift */; }};
		{ids['build_protocol']} /* CircleProtocol.swift in Sources */ = {{isa = PBXBuildFile; fileRef = {ids['swift_protocol']} /* CircleProtocol.swift */; }};
		{ids['build_radio']} /* CircleRadio.swift in Sources */ = {{isa = PBXBuildFile; fileRef = {ids['swift_radio']} /* CircleRadio.swift */; }};
		{ids['build_reasoner']} /* CircleReasoner.swift in Sources */ = {{isa = PBXBuildFile; fileRef = {ids['swift_reasoner']} /* CircleReasoner.swift */; }};
		{ids['build_store']} /* CircleStore.swift in Sources */ = {{isa = PBXBuildFile; fileRef = {ids['swift_store']} /* CircleStore.swift */; }};
		{ids['build_assets']} /* Assets.xcassets in Resources */ = {{isa = PBXBuildFile; fileRef = {ids['assets']} /* Assets.xcassets */; }};
		{ids['build_corebluetooth']} /* CoreBluetooth.framework in Frameworks */ = {{isa = PBXBuildFile; fileRef = {ids['corebluetooth']} /* CoreBluetooth.framework */; }};
/* End PBXBuildFile section */

/* Begin PBXFileReference section */
		{ids['app_ref']} /* CircleMac.app */ = {{isa = PBXFileReference; explicitFileType = wrapper.application; includeInIndex = 0; path = CircleMac.app; sourceTree = BUILT_PRODUCTS_DIR; }};
		{ids['swift_app']} /* CircleMacApp.swift */ = {{isa = PBXFileReference; lastKnownFileType = sourcecode.swift; path = CircleMacApp.swift; sourceTree = "<group>"; }};
		{ids['swift_content']} /* MacContentView.swift */ = {{isa = PBXFileReference; lastKnownFileType = sourcecode.swift; path = MacContentView.swift; sourceTree = "<group>"; }};
		{ids['plist']} /* Info.plist */ = {{isa = PBXFileReference; lastKnownFileType = text.plist.xml; path = Info.plist; sourceTree = "<group>"; }};
		{ids['assets']} /* Assets.xcassets */ = {{isa = PBXFileReference; lastKnownFileType = folder.assetcatalog; path = Assets.xcassets; sourceTree = "<group>"; }};
		{ids['swift_protocol']} /* CircleProtocol.swift */ = {{isa = PBXFileReference; lastKnownFileType = sourcecode.swift; name = CircleProtocol.swift; path = ../apple/shared/CircleProtocol.swift; sourceTree = SOURCE_ROOT; }};
		{ids['swift_radio']} /* CircleRadio.swift */ = {{isa = PBXFileReference; lastKnownFileType = sourcecode.swift; name = CircleRadio.swift; path = ../apple/shared/CircleRadio.swift; sourceTree = SOURCE_ROOT; }};
		{ids['swift_reasoner']} /* CircleReasoner.swift */ = {{isa = PBXFileReference; lastKnownFileType = sourcecode.swift; name = CircleReasoner.swift; path = ../apple/shared/CircleReasoner.swift; sourceTree = SOURCE_ROOT; }};
		{ids['swift_store']} /* CircleStore.swift */ = {{isa = PBXFileReference; lastKnownFileType = sourcecode.swift; name = CircleStore.swift; path = ../apple/shared/CircleStore.swift; sourceTree = SOURCE_ROOT; }};
		{ids['corebluetooth']} /* CoreBluetooth.framework */ = {{isa = PBXFileReference; lastKnownFileType = wrapper.framework; name = CoreBluetooth.framework; path = System/Library/Frameworks/CoreBluetooth.framework; sourceTree = SDKROOT; }};
/* End PBXFileReference section */

/* Begin PBXFrameworksBuildPhase section */
		{ids['frameworks']} /* Frameworks */ = {{
			isa = PBXFrameworksBuildPhase;
			buildActionMask = 2147483647;
			files = (
				{ids['build_corebluetooth']} /* CoreBluetooth.framework in Frameworks */,
			);
			runOnlyForDeploymentPostprocessing = 0;
		}};
/* End PBXFrameworksBuildPhase section */

/* Begin PBXGroup section */
		{ids['main_group']} = {{
			isa = PBXGroup;
			children = (
				{ids['app_group']} /* CircleMac */,
				{ids['shared_group']} /* Shared */,
				{ids['products']} /* Products */,
			);
			sourceTree = "<group>";
		}};
		{ids['app_group']} /* CircleMac */ = {{
			isa = PBXGroup;
			children = (
				{ids['swift_app']} /* CircleMacApp.swift */,
				{ids['swift_content']} /* MacContentView.swift */,
				{ids['plist']} /* Info.plist */,
				{ids['assets']} /* Assets.xcassets */,
			);
			path = CircleMac;
			sourceTree = "<group>";
		}};
		{ids['shared_group']} /* Shared */ = {{
			isa = PBXGroup;
			children = (
				{ids['swift_protocol']} /* CircleProtocol.swift */,
				{ids['swift_radio']} /* CircleRadio.swift */,
				{ids['swift_reasoner']} /* CircleReasoner.swift */,
				{ids['swift_store']} /* CircleStore.swift */,
			);
			name = Shared;
			sourceTree = "<group>";
		}};
		{ids['products']} /* Products */ = {{
			isa = PBXGroup;
			children = (
				{ids['app_ref']} /* CircleMac.app */,
			);
			name = Products;
			sourceTree = "<group>";
		}};
/* End PBXGroup section */

/* Begin PBXNativeTarget section */
		{ids['target']} /* CircleMac */ = {{
			isa = PBXNativeTarget;
			buildConfigurationList = {ids['target_configs']} /* Build configuration list for PBXNativeTarget "CircleMac" */;
			buildPhases = (
				{ids['sources']} /* Sources */,
				{ids['frameworks']} /* Frameworks */,
				{ids['resources']} /* Resources */,
			);
			buildRules = (
			);
			dependencies = (
			);
			name = CircleMac;
			productName = CircleMac;
			productReference = {ids['app_ref']} /* CircleMac.app */;
			productType = "com.apple.product-type.application";
		}};
/* End PBXNativeTarget section */

/* Begin PBXProject section */
		{ids['project']} /* Project object */ = {{
			isa = PBXProject;
			attributes = {{
				BuildIndependentTargetsInParallel = 1;
				LastSwiftUpdateCheck = 1600;
				LastUpgradeCheck = 1600;
			}};
			buildConfigurationList = {ids['project_configs']} /* Build configuration list for PBXProject "CircleMac" */;
			compatibilityVersion = "Xcode 14.0";
			developmentRegion = en;
			hasScannedForEncodings = 0;
			knownRegions = (
				en,
				Base,
			);
			mainGroup = {ids['main_group']};
			productRefGroup = {ids['products']} /* Products */;
			projectDirPath = "";
			projectRoot = "";
			targets = (
				{ids['target']} /* CircleMac */,
			);
		}};
/* End PBXProject section */

/* Begin PBXResourcesBuildPhase section */
		{ids['resources']} /* Resources */ = {{
			isa = PBXResourcesBuildPhase;
			buildActionMask = 2147483647;
			files = (
				{ids['build_assets']} /* Assets.xcassets in Resources */,
			);
			runOnlyForDeploymentPostprocessing = 0;
		}};
/* End PBXResourcesBuildPhase section */

/* Begin PBXSourcesBuildPhase section */
		{ids['sources']} /* Sources */ = {{
			isa = PBXSourcesBuildPhase;
			buildActionMask = 2147483647;
			files = (
				{ids['build_app']} /* CircleMacApp.swift in Sources */,
				{ids['build_content']} /* MacContentView.swift in Sources */,
				{ids['build_protocol']} /* CircleProtocol.swift in Sources */,
				{ids['build_radio']} /* CircleRadio.swift in Sources */,
				{ids['build_reasoner']} /* CircleReasoner.swift in Sources */,
				{ids['build_store']} /* CircleStore.swift in Sources */,
			);
			runOnlyForDeploymentPostprocessing = 0;
		}};
/* End PBXSourcesBuildPhase section */

/* Begin XCBuildConfiguration section */
		{ids['project_debug']} /* Debug */ = {{
			isa = XCBuildConfiguration;
			buildSettings = {{
				ALWAYS_SEARCH_USER_PATHS = NO;
				CLANG_ENABLE_MODULES = YES;
				DEBUG_INFORMATION_FORMAT = dwarf;
				MACOSX_DEPLOYMENT_TARGET = 14.0;
				ONLY_ACTIVE_ARCH = YES;
				SDKROOT = macosx;
				SWIFT_ACTIVE_COMPILATION_CONDITIONS = DEBUG;
				SWIFT_OPTIMIZATION_LEVEL = "-Onone";
				SWIFT_VERSION = 5.0;
			}};
			name = Debug;
		}};
		{ids['project_release']} /* Release */ = {{
			isa = XCBuildConfiguration;
			buildSettings = {{
				ALWAYS_SEARCH_USER_PATHS = NO;
				CLANG_ENABLE_MODULES = YES;
				DEBUG_INFORMATION_FORMAT = "dwarf-with-dsym";
				MACOSX_DEPLOYMENT_TARGET = 14.0;
				SDKROOT = macosx;
				SWIFT_COMPILATION_MODE = wholemodule;
				SWIFT_VERSION = 5.0;
			}};
			name = Release;
		}};
		{ids['target_debug']} /* Debug */ = {{
			isa = XCBuildConfiguration;
			buildSettings = {{
				ASSETCATALOG_COMPILER_APPICON_NAME = AppIcon;
				CODE_SIGN_IDENTITY = "-";
				CODE_SIGN_STYLE = Automatic;
				COMBINE_HIDPI_IMAGES = YES;
				CURRENT_PROJECT_VERSION = 1;
				GENERATE_INFOPLIST_FILE = NO;
				INFOPLIST_FILE = CircleMac/Info.plist;
				LD_RUNPATH_SEARCH_PATHS = "$(inherited) @executable_path/../Frameworks";
				MARKETING_VERSION = 0.1;
				PRODUCT_BUNDLE_IDENTIFIER = app.circle.mac;
				PRODUCT_NAME = "$(TARGET_NAME)";
				SWIFT_EMIT_LOC_STRINGS = YES;
			}};
			name = Debug;
		}};
		{ids['target_release']} /* Release */ = {{
			isa = XCBuildConfiguration;
			buildSettings = {{
				ASSETCATALOG_COMPILER_APPICON_NAME = AppIcon;
				CODE_SIGN_IDENTITY = "-";
				CODE_SIGN_STYLE = Automatic;
				COMBINE_HIDPI_IMAGES = YES;
				CURRENT_PROJECT_VERSION = 1;
				GENERATE_INFOPLIST_FILE = NO;
				INFOPLIST_FILE = CircleMac/Info.plist;
				LD_RUNPATH_SEARCH_PATHS = "$(inherited) @executable_path/../Frameworks";
				MARKETING_VERSION = 0.1;
				PRODUCT_BUNDLE_IDENTIFIER = app.circle.mac;
				PRODUCT_NAME = "$(TARGET_NAME)";
				SWIFT_EMIT_LOC_STRINGS = YES;
			}};
			name = Release;
		}};
/* End XCBuildConfiguration section */

/* Begin XCConfigurationList section */
		{ids['project_configs']} /* Build configuration list for PBXProject "CircleMac" */ = {{
			isa = XCConfigurationList;
			buildConfigurations = (
				{ids['project_debug']} /* Debug */,
				{ids['project_release']} /* Release */,
			);
			defaultConfigurationIsVisible = 0;
			defaultConfigurationName = Release;
		}};
		{ids['target_configs']} /* Build configuration list for PBXNativeTarget "CircleMac" */ = {{
			isa = XCConfigurationList;
			buildConfigurations = (
				{ids['target_debug']} /* Debug */,
				{ids['target_release']} /* Release */,
			);
			defaultConfigurationIsVisible = 0;
			defaultConfigurationName = Release;
		}};
/* End XCConfigurationList section */
	}};
	rootObject = {ids['project']} /* Project object */;
}}
"""
    path = ROOT / "macos" / "CircleMac.xcodeproj" / "project.pbxproj"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    print(path)


if __name__ == "__main__":
    write_ios()
    write_mac()
