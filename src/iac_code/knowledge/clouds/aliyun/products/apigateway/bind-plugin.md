# 绑定插件到 API

返回[API 网关产品入口](knowledge://clouds/aliyun/products/apigateway/apigateway.md)。

`ALIYUN::ApiGateway::PluginAttachment` 用于将插件绑定到 API（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-pluginattachment)）。在 ROS 栈中，它是「把给定插件绑定到指定环境的某个 API」的配置动作，不是插件对象、API、实例、日志配置、流控绑定、后端签名或只读数据源；创建或查询这些对象不能替代绑定声明。本页已覆盖常规生成与排查所需的选择、必填、环境、发布前置、更新与输出事实；仅追加属性、需要完整示例或核实冲突时才读官方资源文档，本页不粘贴模板。

## 排查短路径（按顺序）

按固定顺序排查，上一项未满足时不进入下一项；不要把对象创建成功、栈成功或输出回显当作绑定已生效，也不要臆造状态输出或云端结果（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-pluginattachment)）。

1. **是否需单独绑定声明**：先确认模板由独立的 `ALIYUN::ApiGateway::PluginAttachment` 承担本次绑定；若用 `Condition` 控制，还须确认该条件与输出在目标交付场景为真。
2. **核绑定输入**：再核 `ApiId`（API 编号）、`PluginId`（插件 ID）、`StageName`（环境）均写入本资源、来源正确且均为必填 String；`StageName` 仅取 `TEST`、`PRE`、`RELEASE`。
3. **核发布前置**：绑定或解绑前确认该 API 已发布；未满足时先处理发布，不继续提交绑定或解绑，也不把选择环境当作发布动作。
4. **处理改绑边界**：三项绑定输入均不允许更新，换 API、插件或环境不能原地改；先按更新边界评估新绑定与既有关系处置，替换与解绑完整语义官方未说明。

模板校验错误先停在第 1–2 项；部署阶段绑定或解绑失败进入第 3 项；栈成功但插件未生效回到第 1 项并核对输出边界。

## 何时声明

- **采用**：已确定要绑定的 API、插件与目标环境（测试、预发或线上），需要随 ROS 栈把插件作用到该 API 时，声明 `Type: ALIYUN::ApiGateway::PluginAttachment`。
- **先核形态适用性**：资源正文未证实本类型适用于云原生 API 网关或 AI 网关，产品总览的两类分工不等于本绑定均适用；选型前核验目标网关形态、插件与 API 归属及官方适用说明，未核实不承诺可绑定或生效；形态未定或涉及云原生/AI 网关时读[核验插件绑定的适用网关形态](knowledge://clouds/aliyun/products/apigateway/plugin-form-selection.md)，调用方已固定本类型、只需字段与引用落地时按本条结论执行并如实标注未核实。
- **不采用**：只创建或调整插件、API、实例，只读取实例配置，或只交付日志、流控、签名时，先完成对应决策；这些对象存在或创建成功都不是绑定完成的证据。
- **不是只读查询**：本类型不带 `DATASOURCE` 前缀，会随资源栈提交绑定配置；仅查看既有绑定关系不是本资源的用途，官方摘录未提供对应只读查询类型时不臆造。
- **复用与同栈新建**：官方给出两类绑定场景——复用已有 API 与插件，或同栈新建 API 和插件后再绑定。两类都须单独声明本绑定资源并满足发布前置；复用前确认两个编号指向同一套业务对象，新建场景的输入引用对应创建资源的合法输出或调用方明确给出的来源；依赖、顺序与可运行写法以官方示例为准，不凭记忆补 `DependsOn`。

## 输入、发布与更新

以下事实按官方资源正文核实（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-pluginattachment)）：

- **三项必填且均为 String**：`ApiId` 是要绑定插件的 API 编号（单个编号而不是列表），`PluginId` 是要绑定的插件 ID，`StageName` 是操作 API 的环境；三项均必填、均为 String、均不允许更新。对应入参无特殊结构要求时用 `String`，不要因编号或 ID 字样改成 `Number` 或 `Json`；缺任一项即不满足必填约束，不能用其他资源的字段替代。
- **漏写 `StageName` 不会被 JSON 解析发现**：只写 `ApiId` 与 `PluginId` 时 JSON 仍可解析、参数与引用也可能自洽，但缺必填属性；JSON 解析不能替代资源必填校验。输出只读取其中一项、调用方要求最小字段或「不添加额外字段」，都不能删掉资源定义中的必填项。参数默认值与元数据不属于本资源必填约束，逐项核对见[核验模板字段与引用](knowledge://clouds/aliyun/products/apigateway/schema-verification.md)。
- **环境仅三个取值**：`StageName` 仅取 `TEST`（测试环境）、`PRE`（预发布环境）、`RELEASE`（发布环境）。`PROD`、`ONLINE`、小写或自造组合都属枚举外，会导致模板不合法或绑定到错误环境；枚举是属性取值规则，不据此自动给参数添加 `AllowedValues`。
- **绑定或解绑前 API 须已发布**：官方正文明确，绑定或解绑 API 上的插件时，API 必须处于发布状态，否则会出现绑定或解绑失败。这是云端前置条件，模板 JSON 可解析不代表满足；同栈新建 API 时先完成发布再绑定，复用既有 API 时先确认其已发布，凡触发解绑的栈变更也先按同一条件核对。
- **选环境不等于发布**：`StageName` 只指定操作环境，写入环境值不替代发布动作，也不能让未发布的 API 满足前置条件；发布不由本资源承担，ROS 中表达发布状态与先后顺序的写法官方正文未说明，按官方资源目录与操作文档核实后再定。
- **多环境按环境分别声明**：`StageName` 是单个 String，一个绑定资源只覆盖「一个 API＋一个插件＋一个环境」。同一插件要在测试、预发、线上都生效，须按环境分别声明绑定资源，各自满足 API 已发布前置；跨环境推进不能原地改 `StageName`，是否保留原环境绑定由业务决定，解绑同样要求 API 已发布。
- **替换语义未知**：官方未说明改换绑定目标的替代路径、是否触发替换或对既有绑定关系的影响。处置前按调用方要求评估新建绑定并切换引用，并经官方资源文档核实，不要假设更新会原地改绑或自动替换、解绑旧关系。

## 与相近资源区分

- `ALIYUN::ApiGateway::TrafficControlBinding` 的 `ApiIds` 是 List（入参 `Json`），四项必填且允许更新、无 `Fn::GetAtt` 返回值；本资源 `ApiId` 是单个 String，三项均不允许更新，返回 `PluginId`/`ApiId`。两者环境枚举相同，但属性集、更新标志与输出集不同，不要互换输入、参数类型、更新或输出结论（见[绑定自定义流控策略](knowledge://clouds/aliyun/products/apigateway/bind-traffic-control.md)）。
- `ALIYUN::ApiGateway::Signature` 只创建后端签名对象（见[创建后端签名](knowledge://clouds/aliyun/products/apigateway/create-backend-signature.md)）；后端签名绑定到 API 由 `ALIYUN::ApiGateway::SignatureBinding` 单独声明（见[迁移后端签名绑定](knowledge://clouds/aliyun/products/apigateway/migrate-backend-signature-binding.md)），不要用本资源替代。不要把签名创建或 `SignatureId` 当成插件绑定。出现输入参数问题时，逐个资源核对调用方的明确绑定、其余参数的命名规则和下游引用，检查是否误用实例 ID、分组 ID、流控策略 ID、签名 ID 等另一资源的输入。

## 输出边界

官方资源正文标注 `Fn::GetAtt` 仅返回 `PluginId`（插件 ID）与 `ApiId`（API 编号）（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-pluginattachment)）：

- 合法写法形如 `{"Fn::GetAtt": ["<绑定资源逻辑ID>", "ApiId"]}` 或第二元素取 `PluginId`；第一元素是已声明的绑定资源逻辑 ID，不是类型名段 `PluginAttachment`。
- 本资源不返回绑定状态、生效时间或 `PluginAttachmentId`、`AttachmentId`、`Status` 等属性，不要臆造或跨资源代取；`StageName` 也不是本资源输出，需要环境值时引用模板输入或调用方明确指定的来源。`Fn::GetAtt` 仅回显绑定的 API 与插件标识，不能据此证明插件已在云端生效。
- 官方正文未说明 `Ref` 引用本资源时的返回内容；调用方明确指定输出直接引用资源逻辑 ID 时按其写法原样保留，需要其他输出值时经官方渠道核实。
- 需要其他资源的输出时按其合法输出集读取；创建资源与只读查询支持的返回属性不同，不要跨资源取属性。

## 条件交付与绑定是否生效

- 若模板用 `Condition` 控制绑定资源，条件为假时本次不创建绑定；排查「插件没生效」时先确认绑定资源本次是否真的参与部署。
- 模板已声明多个条件时逐个读其表达式（如 `Fn::Equals` 比较开关参数与取值），选出在「要交付绑定」时为真的条件名并原样沿用；名字像「启用」的条件未必在目标取值下为真。不新造条件函数，调用方给定的写法与操作数顺序原样保留（[条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)）。
- 读取本资源 `ApiId`/`PluginId` 的输出与绑定资源使用一致条件，避免引用本次未创建的绑定资源；通用条件与引用核验见[核验模板字段与引用](knowledge://clouds/aliyun/products/apigateway/schema-verification.md)。

## 官方未说明的依赖与适用边界

以下问题官方资源正文未说明，写入或排障前经[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-pluginattachment)、[产品指南](https://help.aliyun.com/zh/api-gateway/)或工单核实，不要据类型名、属性名或实例资源的形态结论推断：

- 同栈新建 API/插件时，创建、发布与绑定之间的依赖或顺序表达；官方给出两类场景，具体机制以官方示例为准。
- API 是否须属于特定分组，本类型适用的产品形态（传统 API 网关、云原生 API 网关或 AI 网关）及是否受传统版退市时间线影响；形态适用性的核验路径与结论口径见[核验插件绑定的适用网关形态](knowledge://clouds/aliyun/products/apigateway/plugin-form-selection.md)。
- 插件类型兼容、配额与重复绑定/覆盖语义、更新/替换/解绑的完整语义、云端生效结果、时序与状态查询入口。

## 排查入口与证据边界

- 排查始终从本页开头的短路径按序进入；其余小节只展开对应项，不另设第二套顺序。模板校验报错、绑定/解绑失败、栈成功但未生效分别按该路径定位，不凭部署成功推断云端生效。
- 发布状态在 ROS 中的表达、替换/解绑完整语义等官方未说明内容，按[核验模板字段与引用](knowledge://clouds/aliyun/products/apigateway/schema-verification.md)的本地→官方→`GetResourceType` 顺序查阅，临时失败只重试必要查询；不得臆造状态输出或云端结果。
- 本页是已核实摘要，不是完整 schema；未列出的字段不代表不存在，追加属性前先查官方 schema。
