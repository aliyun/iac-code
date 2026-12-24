# 绑定后端签名到 API

返回[API 网关产品入口](knowledge://clouds/aliyun/products/apigateway/apigateway.md)。

`ALIYUN::ApiGateway::SignatureBinding` 用于把 API 与后端签名绑定：按分组、API 编号、签名密钥与目标环境，由栈建立绑定关系（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-signaturebinding)）。它只交付绑定关系：不创建签名密钥、API、API 分组或网关实例，也不做只读查询；密钥创建、更新与 `SignatureId` 输出见[新建后端签名](knowledge://clouds/aliyun/products/apigateway/create-backend-signature.md)，插件绑定、实例、VPC 授权与 ACL 选用见入口对应链接。

## 何时采用

- **已有分组、API 与后端签名密钥，要随栈为指定环境建立绑定**：用本类型。面向线上交付时 `StageName` 取 `RELEASE`，并按实际目标环境核对。
- **建密钥不等于建绑定**：`ALIYUN::ApiGateway::Signature` 只创建密钥并返回 `SignatureId`，目标环境没有绑定声明就没有随栈绑定；只写密钥、漏写绑定，栈创建成功后绑定并未建立。反过来，只写绑定而密钥 ID 无效，绑定也没有可用密钥。
- **绑定只对声明的环境生效**：`StageName` 是单值属性，官方取值仅 `TEST`、`PRE`、`RELEASE`。一条声明只表达一个环境；把 `TEST` 绑定当成线上已配置是漏配，不是环境自动推广。多环境交付逐环境核对是否都有目标声明；多条声明之间是否另有限制，官方摘录未说明，不推断。
- **密钥与 API 可复用或同栈新建**：复用栈外密钥时 `SignatureId` 填已存在的签名密钥 ID，不用签名名称代替；同栈新建时经 `Fn::GetAtt` 取签名资源的 `SignatureId` 返回值，形成先建密钥后绑定的依赖。复用栈外 API 时 `ApiIds` 填已有 API 编号；同栈新建时先声明创建 API 的资源并引用其编号返回值，资源类型与返回属性以对应官方资源定义为准。
- **插件绑定是另一类型**：`ALIYUN::ApiGateway::PluginAttachment` 的「须 API 已发布」前置与「必填项不允许更新」标注只针对插件（见[绑定插件到 API](knowledge://clouds/aliyun/products/apigateway/bind-plugin-to-api.md)）；两者不共享发布前置或更新标注，不要互相套用。

## 四项必填输入核对

[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-signaturebinding)属性表：`ApiIds`、`GroupId`、`SignatureId`、`StageName` 四项均必填，「允许更新」均标注为「是」。以下只列会改变绑定结果与排查结论的核对点，完整属性与 YAML/JSON 示例见官方定义。

- `ApiIds`（List）：要绑定的 API 编号，长度至少 1、最多 100 个。核对它是编号列表而非单个字符串、名称或分组；上限不等于要凑满，也不据此推断账号配额。同栈创建的 API 按其资源定义提供的编号引用，栈外 API 填已有编号。
- `GroupId`（String）：这些 API 所属分组 ID，须与 `ApiIds` 同一分组，不填网关实例 ID、VPC 授权 ID 或分组名称。
- `SignatureId`（String）：后端签名密钥 ID。同栈新建密钥时取 `ALIYUN::ApiGateway::Signature` 的 `SignatureId` 返回值，复用栈外密钥时填已存在 ID；不用签名名称、`SignatureKey`、`SignatureSecret` 或实例 ID 代替。
- `StageName`（String）：取值仅 `TEST`、`PRE`、`RELEASE`，枚举之外的值不满足定义；取值还须与目标环境一致，否则会绑到错误环境。

## 输入绑定与参数承载

- **业务属性各自绑定自己的输入**：四个属性语义不同，输入不能互相替代；逐项核对每个 `Ref` 指向的参数确为本属性声明的输入，防止把交付/启停开关、其他资源的 ID 或另一属性的参数误作绑定值。是否建立绑定由 `Condition` 表达，开关取值不进入业务属性；条件写法见[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。
- **参数类型跟属性走**：`ApiIds` 为列表，用参数承接时常用 `Json`；其余三项跟 String。完整参数类型与写法见[官方参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)与[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
- **「无默认值的必填参数」不等于 `Required` 键**：ROS 参数真正的必填效果来自不写 `Default`——创建栈时未传入该值且无默认值即报错；官方「必须」列约束资源 `Properties`，不会自动迁移成参数键。`Required` 虽是官方参数属性，但仅在前端体现必填展示、不影响参数验证，调用方未逐字点名该键与取值时不写；把「必填参数」当作点名 `Required: true`，会引入调用方未要求的元数据，也不增强校验。`NoEcho`、`AllowedValues`、`AssociationProperty` 等参数键同理，只在调用方明确指定的字段和取值出现时写入（[官方参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- **属性枚举不是「指定的取值限制」**：官方资源文档与 `GetResourceType` 摘要列出的 `TEST`/`PRE`/`RELEASE` 回答的是「`Properties.StageName` 能填什么」，属属性层校验；`Parameters` 下的 `AllowedValues` 回答的是「调用方限定这个输入能传什么」，属参数层约束，两层不互相迁移。判断口径：写参数 `AllowedValues` 前，先找调用方对这个输入取值的明确限制；唯一依据只是资源定义或产品文档的枚举时，即视为调用方未指定，不写入，也不要当作「顺手加固」追加——那会引入调用方未要求的字段。参数定义里出现哪些键，逐项按调用方要求核对。
- **保留已有声明与引用**。参数名、资源逻辑 ID 与条件名按调用方已有声明逐字引用。仅当 `Resources` 下的键是 `SignatureBinding` 时，才使用这个名称引用绑定资源。

## 更新与输出

- **四项均允许更新**：改 API 列表、分组、密钥或环境走栈更新，不按「创建期一次定妥」处理；签名 `SignatureName`、实例创建必填项与插件绑定「不允许更新」的边界都不适用于本类型。官方摘录未说明栈更新时云端如何变更既有绑定（追加、移除还是重建），变更前先核实 ROS 更新行为，不预设替换、拒绝或报错。
- **无 `Fn::GetAtt` 返回值**：官方返回值为「无」，向本资源取 `SignatureId`、`ApiId`、`GroupId` 等字段会失败，输入属性不是输出。要引用本资源就写 `{"Ref": "<绑定逻辑ID>"}`（`<...>` 为占位符，按实际逻辑 ID 替换）；`Ref` 的返回语义官方资料未说明，不推断它等于任一 ID。需要密钥 ID、实例 ID 等字段时向各自资源类型取，归属对比见[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)。

## 常见故障与排查顺序

先分清密钥与绑定，再核对参数声明与四项输入，最后核对更新与输出。

1. **是否声明了绑定**：栈里是否确有 `ALIYUN::ApiGateway::SignatureBinding` 声明且启用条件为真；只有密钥资源或其 `SignatureId` 输出不构成绑定。
2. **参数声明与逐项绑定**：参数名按调用方命名规则逐字核对，四个 `Ref` 各自指向本属性声明的参数；「无默认值」体现为不写 `Default`，`Required` 等元数据未点名不写。
3. **`ApiIds` 列表**：是否为 API 编号列表、长度是否在 1~100、是否都属于 `GroupId` 分组，是否误绑无关开关参数。
4. **`GroupId`**：是否为 API 所属分组 ID，是否误用网关实例 ID 或其他分组。
5. **`SignatureId`**：是否为正确的签名密钥 ID；误用名称、Key/Secret 或其他资源 ID 会绑错密钥。
6. **`StageName`**：是否在 `TEST`/`PRE`/`RELEASE` 内且与目标环境一致；把 `TEST` 当线上已配置会误判交付。
7. **更新与输出**：改绑前核实 ROS 更新行为；栈输出不向本资源取字段。

绑定成功不等于请求验签通过：本资源创建成功只说明绑定关系已建立，后端是否按预期校验签名取决于密钥配置、后端实现与请求内容，须以实际请求验证，方法查[产品指南](https://help.aliyun.com/zh/api-gateway/)。

## 易错边界

- 以为建密钥即完成绑定而漏写绑定声明，或把 `TEST` 绑定当成 `RELEASE` 已配置。
- 把网关实例 ID、签名名称、API 名称、资源逻辑 ID 或交付开关当作 `ApiIds`、`GroupId`、`SignatureId` 的值。
- 从插件绑定搬用发布前置或不可更新结论。
- 把 `StageName` 官方枚举当参数层 `AllowedValues` 写入调用方未指定的输入，或把属性值写成枚举外的环境。
- 把「无默认值的必填参数」落成 `Required: true`，追加调用方未点名的参数键；必填已由无 `Default` 表达。
- 向本资源取 `Fn::GetAtt` 属性，或把绑定成功当成验签通过。

## 须另查官方资料

- 多环境绑定能否并存、同一 API 重复绑定与冲突规则、解绑与栈删除行为、更新期间生效时序、绑定数量配额：官方摘录未说明，查[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-signaturebinding)与[产品指南](https://help.aliyun.com/zh/api-gateway/)。
