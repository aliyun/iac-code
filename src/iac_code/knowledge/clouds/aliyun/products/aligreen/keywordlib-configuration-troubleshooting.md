# 文本库创建与排查

返回主入口：[内容安全 Aligreen](knowledge://clouds/aliyun/products/aligreen/aligreen.md)。本页覆盖 `ALIYUN::Aligreen::KeywordLib` 的创建条件、检测场景与文本库类型匹配、业务场景绑定、更新切换、输入输出核对与常见配置故障，依据[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-keywordlib) 与 ROS `GetResourceType` 结构化约束；完整字段表、取值约束与可运行示例见官方页面。

## 何时创建与绑定业务场景

- 业务需要自维护文本、图片关键词、相似文本或语音关键词命中名单时才声明本资源；云端已有库满足业务口径时沿用，不为补齐资源重复创建。只需要区分审核策略或接收结果推送时，分别评估 `ALIYUN::Aligreen::BizType` 与两类回调，不连带创建文本库。
- 创建至少给出 `KeywordLibName`（文本库名称）与 `ResourceType`（检测场景）。经外部参数承载时，必填靠无默认值生效；逐个资源核对调用方明确绑定的输入，不把交付开关、业务场景名或另一资源的输入误当作文本库名称。
- `BizTypes` 是可选业务场景名称列表，用于把文本库绑定到已确认场景；没有场景隔离需求时省略，不为填写它强制创建 `BizType`。绑定同栈新建场景时，用 `Fn::GetAtt` 取来源资源的 `BizTypeName` 作为列表项，借助引用保证场景先创建；跨栈或复用已有场景时传已确认名称，不重复声明来源资源。

## 创建条件与场景匹配

| 检测场景 `ResourceType` | 官方列出的 `LibType` | 配置判断 |
| --- | --- | --- |
| `TEXT`（文本反垃圾） | `textKeyword`、`similarText` | 关键词命中用关键词文本库，语义相近内容用相似文本库。 |
| `IMAGE`（图文违规检测） | `textKeyword` | 只使用图片关键词文本库口径。 |
| `VOICE`（语音反垃圾） | `voiceText` | 只使用语音关键词文本库；不能照搬文本反垃圾取值。 |

- 新建语音反垃圾库应同时选定 `ResourceType: VOICE` 与 `LibType: voiceText`；`TEXT` 场景的 `textKeyword` 或 `similarText` 属跨场景错配，不能靠后续更新修正。图文违规检测写 `similarText` 或 `voiceText` 同样不成立。
- `LibType` 可选，但官方摘录未给出省略时的服务默认值。业务明确需要关键词、相似文本或语音关键词库时显式写入目标值，不把 `textKeyword` 当作跨场景默认值。未显式配置时的服务口径按[资源 schema 核实与版本差异](knowledge://clouds/aliyun/products/aligreen/schema-verification.md)查证，不推断。
- `Category`（`BLACK` 风险名单、`WHITE` 可信名单、`REVIEW` 疑似名单）、`Language`（`zh`、`en`）、`MatchMode`（`fuzzy`、`precise`）仅在业务要求时写入；这些口径与检测场景、库类型一样创建后不可原地更新，部署前一次选定。`Enable` 控制已创建文本库是否启用，官方默认 `true`，与决定资源是否创建的 ROS `Condition` 不是同一个开关。
- `KeywordLibName` 的长度/字符集不作硬性前端校验：ROS 正文约束列为「无」，`GetResourceType` 摘要另见不超过 20 个中英文字符与下划线且结构化约束为空。未核实前按调用方给定名称原样接入，不据此改名、缩短或替换字符。

## 更新与切换

官方允许原地更新的输入是 `KeywordLibName`、`BizTypes` 与 `Enable`；`ResourceType`、`LibType`、`Category`、`Language`、`MatchMode` 不可更新。

- 只调整名称、业务场景绑定或启用状态时走原地更新，并逐项保留未请求变更的既有配置；仍按库名称引用该库的调用方需同步核对。停用不等于删除，确认业务不再依赖后再按请求收敛。
- 既有库换检测场景、库类型或创建时定型的类别、语言、匹配口径时，按“新建目标库、验证、切换引用、再收敛”处理。旧库在调用方切换与验证完成前保持可用，不删除、不改名、不改未请求配置。
- 栈更新对不可更新属性的实际处置未核实时，按[资源 schema 核实与版本差异](knowledge://clouds/aliyun/products/aligreen/schema-verification.md)查询官方口径，不宣称栈会自动替换或删除旧库。

## 输入绑定与输出核对

- 属性名以 ROS schema 为准：本类型名称属性是 `KeywordLibName`，不是 API 或别名口径里的 `LibName`。参数按“逻辑 ID＋属性原名”命名时逐字使用官方属性名；不要因 API 别名缩短参数名，也不要互套 `BizTypeName` 或回调名称规则。
- 参数类型跟随属性：`KeywordLibName`、`ResourceType`、`LibType` 用 `String`，`BizTypes` 用 `Json` 整体承载 JSON 数组，`Enable` 用 `Boolean`。调用方指定的 `Ref`、`Fn::GetAtt`、参数名与取值限制按其表达式逐项核对，不因知识库示例改写。
- `Fn::GetAtt` 只取官方返回属性。可用返回包括 `BizTypes`、`Category`、`Enable`、`KeywordLibId`、`KeywordLibName`、`Language`、`LibType`、`MatchMode`、`ResourceType`；`KeywordLibId` 只能作为返回属性获取，不是输入属性，也不用输入参数取值冒充资源返回值。换库后 `KeywordLibId` 会变化，输出与调用方须指向新逻辑 ID。

## 常见故障排查顺序

1. 创建报缺少必填项：先核对 `KeywordLibName` 与 `ResourceType` 是否写入 `Properties`，再查属性名是否为官方名称、参数是否已声明并绑定本资源专属输入。
2. 语音库校验或运行不符预期：核对 `ResourceType` 是否为 `VOICE`、`LibType` 是否为 `voiceText`；发现照搬文本反垃圾取值时按新建切换处理，不提交不可更新属性的原地修改。
3. 更新被拒绝或口径未变：确认目标字段是否不可更新；命中检测场景、库类型、类别、语言或匹配方式时走新建切换，不在旧库上反复重试。
4. 业务场景未命中：核对 `BizTypes` 场景是否存在、名称是否与 `BizType` 输出一致、列表是否不超过 2 项；同栈新建场景时确认创建顺序已由引用或方案显式依赖保证。
5. 下游引用失效：核对 `Fn::GetAtt` 的资源逻辑 ID 与返回属性；换库后先切换引用，旧库下线前不删除旧资源声明。

## 易错边界

- 漏写名称或检测场景，为语音反垃圾照搬 `textKeyword` 或 `similarText`，或把 `LibType` 的“可选”当成已核实默认值。
- 试图原地修改检测场景、库类型、类别、语言或匹配方式；调用方尚未切换就删除旧库。
- 把 `BizTypes`、`BizTypeImport`、`KeywordLibName` 等不同资源的输入互套，或把仅返回的 `KeywordLibId` 写入 `Properties`。
- 离线核对只确认模板取值、绑定与官方约束；云端创建、库内容导入、场景绑定后的审核效果与实际命中率需部署后验证。
