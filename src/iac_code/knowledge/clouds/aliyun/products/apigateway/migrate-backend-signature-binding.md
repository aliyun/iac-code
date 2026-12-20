# 迁移后端签名绑定

返回[API 网关产品入口](knowledge://clouds/aliyun/products/apigateway/apigateway.md)。

`ALIYUN::ApiGateway::SignatureBinding` 用于把后端签名绑定到 API（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-signaturebinding#concept-61483-zh)）。本页面向把栈外已有后端签名与同分组一批 API 的绑定配置迁入 ROS 统一管理的场景：绑定配置须单独声明，签名对象复用既有 ID，避免为纳管绑定而重建密钥、改变后端校验所用凭据。完整属性定义与可运行示例见官方资源文档，不在本页粘贴模板。

## 何时采用与复用保护

- **采用**：已确定既有后端签名、API 分组、目标环境和 API 清单，需要由 ROS 栈声明或更新这批 API 的签名绑定配置时，声明 `Type: ALIYUN::ApiGateway::SignatureBinding`。
- **复用既有签名，不重建密钥**：迁移目标是纳管绑定关系，不是重新生成密钥。`SignatureId` 指向要复用的既有签名；新建 `ALIYUN::ApiGateway::Signature` 会引入新的签名对象；若随之重建或轮换 `SignatureKey`/`SignatureSecret`，后端仍按原密钥校验会被破坏，不要用新建或轮换代替复用。确需轮换时，按[创建后端签名](knowledge://clouds/aliyun/products/apigateway/create-backend-signature.md)另行评估更新与替换边界，并先确认后端校验同步。
- **创建不等于绑定**：`ALIYUN::ApiGateway::Signature` 只创建签名对象；创建成功、栈更新成功或取得 `SignatureId` 都不证明 API 已绑定。迁移时仍须有本绑定资源承担绑定配置，缺了它模板内没有资源承担绑定职责。
- **不是只读查询**：本类型不带 `DATASOURCE` 前缀，会随资源栈提交绑定配置；仅查看既有绑定关系不是本资源用途。官方摘录未提供签名绑定的只读查询类型，不臆造。
- **不创建分组、API 或签名**：本资源消费 `GroupId`、`ApiIds`、`SignatureId` 等输入；分组、API 与签名对象由既有资源或对应创建流程提供。不要把删除绑定资源理解为删除或轮换栈外签名；官方未说明删除本资源对既有云端绑定和签名对象的影响。
- **同栈新建签名再绑定**：确需新建或轮换密钥时才同时声明签名创建资源与本绑定资源，并同步安排后端更换密钥。官方示例将 `SignatureId` 写为对签名资源逻辑 ID 的 `Ref`；`Signature` 文档另列 `Fn::GetAtt` 输出 `SignatureId`。调用方指定写法时原样保留，不擅自互换；依赖与顺序以官方示例为准，不凭记忆补 `DependsOn`。同一模板按条件在新建与复用间切换时，绑定与输出同处所选分支：新建分支才引用新建签名，复用分支沿用既有 ID，逐项核对见[创建后端签名](knowledge://clouds/aliyun/products/apigateway/create-backend-signature.md)。

## 迁移前逐项核对绑定输入

以下事实按官方资源正文与离线 schema 摘要核实（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-signaturebinding#concept-61483-zh)）：

- **API 清单**：`ApiIds` 为 List、必填、允许更新，是要操作的 API 编号；一次最多 100 个，离线摘要另见最小 1。它是列表，不是插件绑定的单个 `ApiId`。批量 JSON 列表可用 `Json` 入参；官方示例也用单个 String 入参包装成一项列表。沿用调用方已声明参数类型与指定来源，不擅自改型。
- **分组**：`GroupId` 为 String、必填、允许更新，是要操作的 API 所属分组 ID。不要用网关实例 ID、VPC ID 或签名 ID 替代。
- **签名**：`SignatureId` 为 String、必填、允许更新，是要操作的签名密钥 ID。这里填签名对象 ID，不是 `SignatureKey`、`SignatureSecret` 或 `SignatureName`。
- **环境**：`StageName` 为 String、必填、允许更新，是要操作的 API 环境；取值仅 `TEST`、`PRE`、`RELEASE`。`PROD`、`ONLINE`、小写或自造组合不在官方枚举内。枚举是属性取值规则，不据此自动给参数添加 `AllowedValues`；调用方明确列出参数取值限制时才按其要求处理（见[核验模板字段与引用](knowledge://clouds/aliyun/products/apigateway/schema-verification.md)）。
- **改指输入来源不等于删旧参数**：调用方要求某属性（如 `ApiIds`）改由另一已声明入参提供时，只改该属性的引用来源，沿用该入参既有的 `Type` 等字段，不新建同义参数，也不顺带改动其余属性的引用；被替换下来的原参数声明按调用方要求原样保留，即使不再被任何资源引用也不删除。字段最小化本身不授权删除模板既有的参数、资源、输出或条件；删除须另有调用方明确要求。
- 四项缺任一项即不满足必填约束；JSON 可解析或参数引用自洽不能替代资源必填校验。出现输入参数问题时，逐个资源核对调用方明确绑定、其余参数命名与下游引用，确认没有误用另一资源输入。
- 业务上先核对 API 清单属于同一 `GroupId`，且目标环境正是要迁移的绑定环境。官方正文未说明 `ApiIds` 与 `GroupId` 的交叉校验或自动纠正规则，不要假设云端会修正错配。选择环境不等于发布 API；API 是否须已发布或处于特定状态，本资源正文未说明，不套用插件绑定的发布前置。
- 超过 100 个 API 时，不能把超限清单当作一次合法绑定输入。官方正文未说明拆分、分批或多个绑定资源的合并语义；处置方式经官方渠道核实后再定。

## 更新与既有关系保护

- 四项均允许更新，只表示属性值可随资源栈更新提交；官方未说明更新是原地改绑、触发替换，还是如何解绑旧关系，也未说明对既有绑定和后端校验的影响。不要把“允许更新”当作原地改绑或自动解绑承诺。
- 迁移既有绑定时，保持 `SignatureId` 指向原签名，避免重建或轮换密钥导致后端校验失败。确需更换签名、分组、环境或 API 清单时，先评估既有绑定关系处置与回滚路径，再提交更新。
- 从 `ApiIds` 移除编号、更换 `SignatureId` 或切换 `StageName` 是否解除原有绑定，官方未说明；改绑或缩小范围前按调用方要求评估处置路径并经官方渠道核实，不承诺原地生效或自动解绑。
- 官方正文未说明删除本资源对既有云端绑定关系的影响；不要假设删除栈资源一定保留或一定解除绑定。涉及既有资源保护时，先经官方资源文档与操作文档核实。
- 更新提交的 `ApiIds` 仍按一次最多 100 个核对；超限拆分方案未经官方说明不自行假定。

## 输出与生效边界

- 官方资源正文标注 `Fn::GetAtt` 无返回值。不要臆造 `SignatureBindingId`、绑定状态、生效时间等输出，也不要对本资源使用 `Fn::GetAtt` 或从实例、数据源、签名创建、流控/插件绑定资源代取。
- 官方正文未说明 `Ref` 引用本资源时的返回内容；调用方明确指定输出直接引用资源逻辑 ID 时按其写法保留，但该引用不是绑定生效证据。
- 没有绑定状态输出，因此不能以“签名已创建”“绑定资源已提交”或“资源栈成功”证明云端绑定已生效。需要确认实际生效时，按[产品指南](https://help.aliyun.com/zh/api-gateway/)或官方操作文档查询，不臆造云端结果。

## 与相近资源区分

- [创建后端签名](knowledge://clouds/aliyun/products/apigateway/create-backend-signature.md)：`ALIYUN::ApiGateway::Signature` 负责创建签名对象，输出仅 `SignatureId`；不承担绑定。
- [绑定自定义流控策略](knowledge://clouds/aliyun/products/apigateway/bind-traffic-control.md)：`ALIYUN::ApiGateway::TrafficControlBinding` 与本资源共用 `ApiIds`、`GroupId`、`StageName` 三项输入，同样四项必填、允许更新、无 `Fn::GetAtt` 返回值，但第四项是 `TrafficControlId`（流控策略），不能替代后端签名绑定。
- [绑定插件到 API](knowledge://clouds/aliyun/products/apigateway/bind-plugin.md)：`ALIYUN::ApiGateway::PluginAttachment` 绑定插件，输入是单个 `ApiId` 与 `PluginId`，三项均不允许更新且返回 `ApiId`/`PluginId`；其“API 须已发布”前置出自插件正文，本资源正文未作同样说明，不能互相套用输入、更新标志、前置条件或输出。

## 官方未说明的依赖与适用边界

以下问题官方资源正文未说明，写入或排障前经[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-signaturebinding#concept-61483-zh)、[产品指南](https://help.aliyun.com/zh/api-gateway/)或工单核实，不要据类型名、属性名或实例资源的形态结论推断：

- `SignatureId` 指向的签名、`ApiIds` 对应的 API 与分组是否必须预先存在，API 是否须先发布或处于指定状态。
- 同栈新建签名后再绑定时的依赖或顺序表达。
- 把栈外已存在的绑定关系纳入资源栈时的接管或导入语义，以及对已存在绑定重复提交是覆盖、报错还是无变化；不假设“声明即接管”或“重复绑定幂等”。
- 本类型适用的产品形态（传统 API 网关、云原生 API 网关或 AI 网关）及是否受传统版退市时间线影响；实例与数据源的形态归属依据是专享实例规格命名锚点，本类型没有对应锚点，不能套用。
- 配额、更新替换与解绑的完整语义、云端生效结果、时序与绑定关系查询入口。

## 排查顺序

出现输入参数、类型或输出问题时，先离线逐项核对，再考虑云端语义：

1. **职责与条件**：确认模板存在独立的 `ALIYUN::ApiGateway::SignatureBinding`，`Type` 写完整类型名，不用未解析占位、签名创建资源或数据源替代；用 `Condition` 启停时沿用模板已声明且在本次交付场景为真的条件名，绑定资源与其输出用一致条件，条件为假本次不提交绑定。同一模板含新建/复用分支时，同时核对创建、本绑定与输出的条件及 `SignatureId` 来源。只检查签名创建、实例、日志或流控资源不能证明绑定已交付。
2. **输入**：逐项回读 `ApiIds`、`GroupId`、`SignatureId`、`StageName` 的来源，先确认没有误用交付开关、另一属性或另一资源所需输入（如 `TrafficControlId`、`PluginId`、`InstanceId`），再核对参数名与调用方命名约束。调用方明确指定输入来源或引用写法时按其指定原样保留。`ApiIds` 是列表，入参类型按调用方声明与官方示例核对；其余三项 String。
3. **取值**：四项均已提供；`ApiIds` 列表长度在 1~100；`StageName` 在 `TEST`、`PRE`、`RELEASE` 内；业务上确认 API 属于指定分组、环境与签名指向同一套对象。
4. **复用与更新**：确认没有误重建或轮换既有密钥；允许更新不推断原地改绑、替换或解绑语义。
5. **输出**：本资源无 `Fn::GetAtt` 返回值；需要其他资源输出时按对应资源合法输出集读取，不跨资源代取。出现类型或输出错误时，分别核对创建资源与只读查询各自支持的返回属性。
6. **层级**：模板未声明、被条件跳过、字段指向错误对象可在模板内核对；签名/API 前置、接管与更新替换、云端生效按官方渠道核实，不凭部署成功推断。

本页是已核实摘要，不是完整 schema；未列出的字段不代表不存在，追加属性前先查官方资源文档。字段核验、工具失败处置与交付前离线校验见[核验模板字段与引用](knowledge://clouds/aliyun/products/apigateway/schema-verification.md)。
