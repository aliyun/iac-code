# 创建并发布服务目录产品版本

在阿里云 ROS 模板中使用 `ALIYUN::ServiceCatalog::ProductVersion`，为已存在的服务目录产品接入一版可部署模板时，采用本专题。本页覆盖该资源的产品能力、多版本生命周期决策与排查判断；其他部署模式的条件必选项以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-servicecatalog-productversion)为准。产品级选型与入口见[服务目录 ServiceCatalog 产品入口](knowledge://clouds/aliyun/products/servicecatalog/servicecatalog.md)。

## 何时采用

- 产品已经存在，模板内容准备就绪，需要发布为新的产品版本，或在同一产品下维护多个可选版本并逐步完成新旧切换。
- 产品已有在线版本，模板内容迭代后需要发布新版本，并让旧版本带退场提示逐步下线。
- 需要把版本创建纳入 ROS 模板的参数化、条件化与输出管理，而不是只在控制台手工操作。
- 产品本身尚不存在时不适用：先创建产品并取得 `ProductId`。创建产品的资源类型不在本专题覆盖范围内。
- 仅需为已发布产品指定启动身份时，不使用本资源，改用[为产品组合配置启动约束](knowledge://clouds/aliyun/products/servicecatalog/configure-launch-constraint.md)。

## 依赖与前置条件

- `ProductId` 必填，指向已存在的产品。复用已有产品时，产品 ID 由调用方作为参数传入；若产品由同一 ROS 栈内其他资源创建，应引用其可用 ID 输出，并按需要显式声明依赖。
- `ProductVersionName` 必填，用于区分发布内容。命名规则以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-servicecatalog-productversion)和企业版本管理策略为准，不把 URL、时间戳或环境名固化成通用规则。
- `TemplateType` 必填，须与 `TemplateUrl` 所指模板的实际类型一致。[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-servicecatalog-productversion)定义的取值为 `RosTerraformTemplate`（ROS 支持的 Terraform 模板）与 `RosStandardTemplate`（标准 ROS 模板）；选用 `RosTerraformTemplate` 时，模板内容还须满足 Terraform 与 ROS 集成要求，见 [ros/terraform-template.md](knowledge://clouds/aliyun/products/ros/terraform-template.md)。
- `TemplateUrl` 必填，应指向受信任且服务可获取的模板地址，不在 URL 中携带凭证；模板内部需要的敏感值由调用方在部署流程中提供。
- 同一产品下多版本并存时，各版本用独立的 `ProductVersion` 资源表达：`ProductId` 相同，`ProductVersionName` 区分发布内容，模板类型与模板地址分别属于各自版本，不要用一个资源同时承载两套模板。

## 配置判断

- `Active` 可选，boolean，官方含义是指定产品版本是否激活；是否设置以及新旧版本切换时如何调整，见下文“多版本生命周期：新建版本还是原地更新”。
- `Guidance` 可选，用于表达版本推荐信息或生命周期状态；四个取值的确切语义与选用条件见下文“多版本生命周期：新建版本还是原地更新”。
- 官方枚举与参数取值限制是两层：`TemplateType` 与 `Guidance` 的官方有效取值用于资源属性取值核对与版本选型判断，由资源侧按官方 schema 校验，不等于调用方指定的参数取值限制。仅当调用方明确要求限定某输入取值时，才给对应参数添加 `AllowedValues`，并逐字采用[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-servicecatalog-productversion)的取值列表与顺序，不凭记忆或二手摘要改写、增删或调换；未要求时，不要因为本页或资源 schema 列出取值就自动把枚举写成参数 `AllowedValues`，也不要顺带添加 `Default`、`Label`、`Description` 等未要求的参数元数据。参数语法见 [ros/template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
- `Description` 可选，长度为 1–128 个字符；仅在确有运维说明价值时填写。
- 多环境发布先判断共享方式：同一产品下多个版本便于统一模板内容与版本演进；分别创建产品便于隔离授权、组合和生命周期，但需要分别维护产品 ID。
- 版本发布只是把模板接入产品；最终用户能否经产品组合启动，还取决于组合关联、授权与启动约束等配套条件。

## 多版本生命周期：新建版本还是原地更新

[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-servicecatalog-productversion)的“允许更新”列是判断改动方式的第一依据：

- 允许原地更新：`ProductVersionName`、`Active`、`Description`、`Guidance`。仅调整版本名称、运维说明、推荐信息或激活状态时，更新既有版本即可，不需要为这类元数据改动另建版本。
- 不允许更新：`ProductId`、`TemplateType`、`TemplateUrl`。三者锁定版本所属产品、模板类型与模板地址；模板内容迭代、模板类型更换或产品归属变化都不能通过修改旧版本完成。即便这些字段经参数 `Ref` 传入，“允许更新”仍按更新栈时解析后的属性取值判断：只调整可变字段的更新中，这三个字段对应的传入值须与更新前一致。

`Guidance` 的官方语义与选用条件：`Default` 不提供推荐信息且为默认值，适合无需特别引导选择时；`Recommended` 是推荐版本，适合希望最终用户优先选用时；`Latest` 是最新版本，适合表达当前最新内容时；`Deprecated` 是即将停用的版本，适合进入下线流程时。同一版本只有一个 `Guidance`，多版本并存时逐版本分别设置，不把四个取值当作必须逐个轮转的流程。

产品已有在线版本、模板内容迭代后需发布新版本并逐步下线旧版本时，按以下顺序处理：

1. 新模板就绪并核对 `TemplateType` 与模板实际类型一致后，在同一 `ProductId` 下新建 `ProductVersion`，用新的资源逻辑 ID 与新的 `ProductVersionName` 承载新的 `TemplateType` 与 `TemplateUrl`，按业务需要设置 `Active` 与 `Guidance`。
2. 新版本经产品组合关联、授权与启动约束验证可用后，把仍需保留但即将下线的旧版本 `Guidance` 原地更新为 `Deprecated`；推荐或最新标记按治理口径落在新版本上，避免并存版本发出相互冲突的推荐信号。
3. 待最终用户迁移完成后再按治理策略关闭旧版本 `Active`。官方文档未规定停用冷却期或强制时序，时间窗口由产品治理策略决定，不在模板中推断。
4. 交付前逐版本核对状态组合：`Guidance` 只表达推荐信息，`Active` 只表达是否激活，两者不能互相替代。不要用 `Deprecated` 代替停用动作，也不要在未验证新版本前直接关闭旧版本。

边界归纳：凡是换模板或换产品归属，新建版本；凡是只改版本名称、描述、推荐标记或激活状态，在既有版本上原地更新。旧版本何时彻底移除属于业务迁移确认问题；状态标记不自动执行下线时间表。

## 输出与易错边界

- `Fn::GetAtt` 合法输出包括 `Active`、`CreateTime`、`Description`、`Guidance`、`ProductId`、`ProductVersionId`、`ProductVersionName`、`TemplateType`、`TemplateUrl`。引用规则见 [ros/ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)。
- `ProductVersionId` 是版本标识，常用于模板 Outputs；`ProductId` 也是合法输出，可回传所属产品 ID，不要与版本 ID 混用。每个版本有独立的 `ProductVersionId`，改用新版本后，下游引用旧版本标识处须同步指向新版本。
- 常见错误包括：试图原地更换既有版本的 `TemplateUrl` 或 `TemplateType`，该路径换不进新模板；上线新版本后漏把旧版本 `Guidance` 标为 `Deprecated`，或漏按停用计划评估 `Active`，导致最终用户继续选用即将停用的旧版本；把 `ProductVersionName` 可更新误解为模板内容可原地演进；在同一产品下发布新版本时误传其他 `ProductId`；`TemplateType` 与模板实际格式配错、未经调用方要求把属性枚举转成参数 `AllowedValues` 或在调用方指定限制时偏离官方取值、在产品尚未存在时先行创建版本、把 `ProductVersionId` 当作 `ProductId` 复用，或把属于 `Constraint` 的 `Config` 写入本资源。
- 模板或 schema 校验通过不代表产品存在、URL 可访问或模板内容合法；失败时先核对产品 ID、URL 有效性、类型匹配与组合侧授权。
- 字段细节以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-servicecatalog-productversion)和 ROS `GetResourceType` 返回的 schema 为准；本页只保留会影响设计、配置或排查结论的字段与条件。

## 官方来源

- `ALIYUN::ServiceCatalog::ProductVersion` 资源 schema：https://help.aliyun.com/zh/ros/developer-reference/aliyun-servicecatalog-productversion
