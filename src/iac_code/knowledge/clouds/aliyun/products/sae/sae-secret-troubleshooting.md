# SAE 保密字典（Secret）常见故障与配置排查

本专题属于 [SAE 产品入口](knowledge://clouds/aliyun/products/sae/sae.md)。命名空间的新建、复用与纳管决策见入口的 Namespace 迁入单点分流与资源导航；命名空间 ID 写法与只读查询见[创建 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-create.md)与[复用与查询已有 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)。

## 何时采用

用 ROS 在 SAE 命名空间内创建保密字典，存放私有镜像仓库的用户名与密码，供部署时拉取镜像鉴权；或建栈失败、参数校验不通过、凭据轮换、栈更新后名称/类型/凭据未按预期变化时逐项定位。`ALIYUN::SAE::Secret` 是创建型资源，由栈负责新建与配置，不能用只读数据源代替，也不替代命名空间资源。它不是通用配置存储或证书存储：官方资源页「当前支持的类型」只列出 `kubernetes.io/dockerconfigjson`（存储镜像仓库用户名和密码、用于部署时拉取镜像鉴权）。属性、约束与返回值依据 [ALIYUN::SAE::Secret 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sae-secret)。

## 用途边界与资源依赖

- **类型范围以资源页为准**：`GetResourceType` 属性摘要的 `AllowedValues` 另列出 `Opaque`、`kubernetes.io/tls`，与资源页「当前支持」不一致。schema 允许取值不等于该用途已获官方支持或 SAE 部署链路可用；不要把 `AllowedValues` 当作支持用途白名单，也不据此断言其他取值必然失败。确需其他类型先查官方完整定义或 `GetResourceType` 并确认 SAE 侧用法，不按 Kubernetes 原生 Secret 类型推断。
- **命名空间必须先存在**：`NamespaceId` 必填，指向目标命名空间。同栈新建时用 `ALIYUN::SAE::Namespace` 的输出传入，既给标识也建立先创建后使用的依赖；复用已有命名空间时由参数或 `DATASOURCE::SAE::Namespace` 提供标识。最短局部片段：

```json
"NamespaceId": {"Fn::GetAtt": ["<命名空间资源逻辑ID>", "NamespaceId"]}
```

- **默认命名空间只填地域 ID**：官方明确所在命名空间为默认命名空间时只需填写 RegionId（常见示例 `cn-beijing`），不必先创建命名空间资源，也不拼造完整命名空间 ID；自定义命名空间填该命名空间自身的 ID，且地域与资源栈一致。命名空间不存在或地域不匹配时先按命名空间专题核对标识（数据源输出 `BelongRegion` 可核对地域归属）。不要套用命名空间短版 ID 的字符/长度约束到 Secret 的 `NamespaceId`。
- **Secret 只是凭据载体**：创建成功不代表应用已用上该凭据。应用部署侧引用保密字典的方式不在该资源定义内，按 [SAE 官方文档](https://help.aliyun.com/zh/sae/)的镜像部署说明核实，不在模板里臆造应用侧属性。账号密码由调用方通过参数传入（可用 `NoEcho` 遮蔽回显），模板、示例与输出中不写真实凭据。
- **只读查询另查**：本知识库未覆盖 Secret 的只读数据源类型，需要查询已有 Secret 时按[SAE 资源字段核对与查询入口](knowledge://clouds/aliyun/products/sae/schema-lookup.md)查 ROS 资源目录与 `GetResourceType`；可用输出与引用边界见第 8 步。

## 建栈失败：逐项判定

按以下顺序核对，判定依据是官方资源页的「必须／允许更新／约束」列：给定名称、类型、数据与命名空间取值时，按第 1–5 步判定是否满足创建约束；给定改动的属性名时，直接按下文「栈更新不生效」判定能否原地更新。

1. **类型是否受支持**：`SecretType` 必填，镜像拉取凭据填 `kubernetes.io/dockerconfigjson`，逐字一致（含 `kubernetes.io/` 前缀）；其他取值按上节「类型范围」判断。
2. **名称是否合规**：`SecretName` 必填，必须以字母开头，数字或下划线开头一定不满足。资源页写允许字母、数字、下划线（_）组合；`GetResourceType` 摘要的 `AllowedPattern` 为 `^[a-zA-Z][a-zA-Z0-9_-]*$`（另含连字符 `-`）。两处不一致时取更严格的交集（字母开头＋字母数字下划线）最稳妥；连字符可能通过 schema 校验，但资源页未列出，确需时先查官方完整定义。长度上限官方摘录未给出，需要时查 schema。该约束只属于 `SecretName`，不要加到 `NamespaceId`，也不要把短版 ID 的 20 字符、仅小写字母数字约束套到 `SecretName`。
3. **数据是否按官方格式包裹**：`SecretData` 必填、类型为 Map、允许更新。官方格式是外层 Map 用 `Data` 键包裹一段键值对字符串（k 为键、v 为值，均按字符串填写）；`Data` 的值是序列化后的 JSON 对象字符串，不是嵌套对象。常见错误：键值对直接平铺在 `SecretData` 下、缺少 `Data` 外层、把 `Data` 写成对象、或把整段塞进 `String` 参数。写进 JSON 模板时内层引号按 JSON 规则转义（资源页示例排版未转义）。最短局部片段（属性节选，非完整模板、非凭据）：

```json
"SecretData": {"Data": "{\"k1\":\"v1\", \"k2\":\"v2\"}"}
```

   `dockerconfigjson` 内层键名与取值结构资源页摘录未给出，按 SAE 镜像部署文档或 schema 核实，不臆造键名。
4. **必填项是否齐全**：`NamespaceId`、`SecretName`、`SecretType`、`SecretData` 四个属性在官方定义中「必须」列均为「是」，缺任一项即不满足定义；不要因为数据源查询属性可选而放松创建输入。
5. **命名空间取值是否正确**：默认命名空间只填地域 ID，自定义命名空间填该命名空间自身的 ID 且地域与资源栈一致；同栈场景确认引用的是命名空间资源的 `NamespaceId` 输出，不要拿数据源的短版 ID 查询值或拼错的参数名代替。
6. **参数类型与绑定是否对应**：`SecretData` 是 Map（对象），承载参数用 `Json`，不能用 `String`；`NamespaceId`、`SecretName`、`SecretType` 为 String，整数用 `Number`、列表用 `Json`（可用类型见 [Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。参数名由调用方自定，属性名按官方拼写固定；调用方已显式给出参数名或引用表达式的输入按该绑定原样接线，其余输入才按调用方默认命名补齐，同一输入只对应一个来源，不为已显式绑定的输入再生成重复参数。重点检查业务属性没有误绑到控制开关／条件参数或另一个资源的输入，下游引用指向本资源输出。命名空间侧逐项清单另见[SAE 命名空间参数绑定与输出引用核对](knowledge://clouds/aliyun/products/sae/sae-namespace-binding-and-outputs.md)。
7. **必填与校验分属两层**：参数必填由不设置 `Default` 表达；参数级 `AllowedValues`、`AllowedPattern`、`MaxLength` 只在调用方对该输入明确给出取值限制时才写，schema 宽枚举与条件式通用写法约定都不构成附加理由。`NoEcho` 只遮蔽回显，不是类型、名称或格式校验，参数级校验也不扩大资源当前支持用途；指定值超出资源页当前支持用途时先按上节「类型范围」确认，不宣称可部署。
8. **输出引用是否越界**：`Fn::GetAtt` 可用输出仅 `SecretId`（Secret 实例 ID）与 `NamespaceId`（所在命名空间 ID），逻辑 ID 必须指向 Secret 资源本身。不要对 Secret 引用 `SecretName`、`SecretData`、`SecretType` 等输入属性，也不要引用命名空间数据源的详情字段；`Ref` 返回值现有摘录未覆盖，使用前查官方定义。
9. **条件与依赖是否一致**：资源与其输出受同一条件控制，模板已有同语义条件时优先复用、不新建语义重复的条件；条件关闭时输出不得引用未创建的资源；同栈先建命名空间再建 Secret 时引用链完整，无直接引用时按需 `DependsOn`（[资源（Resources）](https://help.aliyun.com/zh/ros/user-guide/resources)、[条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)）。

## 栈更新不生效：先分清可更新与不可更新属性

- **允许更新**：`SecretData`。轮换镜像仓库凭据可以原地更新；更新后核对模板中的 `Data` 包裹格式与参数取值确实发生变化，再核对下游引用。
- **不允许更新**：`NamespaceId`、`SecretName`、`SecretType`。改名称、改类型或换命名空间都不是原地更新，须按 ROS 更新行为确认是否替换及其影响：`SecretId` 是否变化、旧实例删除路径、下游引用与应用拉取凭据是否受影响。变更前用更改集预览（[CreateChangeSet](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-createchangeset)、[资源（Resources）](https://help.aliyun.com/zh/ros/user-guide/resources)）；需要保留旧实例时按[存量 SAE 命名空间迁入栈管理与既有资源保护](knowledge://clouds/aliyun/products/sae/sae-namespace-import-and-protection.md)的资源级 `DeletionPolicy: Retain` 与栈级保护机制处理。
- **「更新后没生效」按顺序确认**：改的是否确为 `SecretData`（改名称或类型不属于原地更新，按 ROS 更新行为确认是否替换）→ 更改集是否已执行、栈事件是否成功 → 应用侧是否重新部署或重新拉取镜像才会使用新凭据。
- **下游引用同步核对**：若替换导致 `SecretId` 变化，凡引用旧 `SecretId` 的输出或下游资源都要重新核对；`NamespaceId` 输出用于确认归属命名空间。
- **应用侧生效属未确认**：Secret 更新与 SAE 应用重新拉取镜像／重新部署的联动，现有官方摘录未覆盖；不要假设栈更新成功即完成应用侧凭据生效，先在 [SAE 产品文档](https://help.aliyun.com/zh/sae/)的部署与镜像相关文档核实。

## 未覆盖字段

本页拼写、必填性、更新行为与输出列表已对照 [ALIYUN::SAE::Secret 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sae-secret) 核实。`dockerconfigjson` 内层键名、应用侧引用与凭据生效联动、名称长度上限、`Ref` 返回值、输出 `NamespaceId` 是否带地域前缀不在资源页摘录内，按[SAE 资源字段核对与查询入口](knowledge://clouds/aliyun/products/sae/schema-lookup.md)查官方完整定义或 `GetResourceType`，或按 [SAE 官方文档](https://help.aliyun.com/zh/sae/) 的镜像部署说明核实，未确认前不臆造键名、应用属性或「更新即生效」结论。其他产品的凭据管理资源（如 KMS Secret）不是本类型的定义依据。

## 易错边界

- 把保密字典当通用配置／证书存储，或把 schema 宽枚举当作官方支持用途白名单。
- 名称以数字或下划线开头，或把名称／短版 ID 约束加到错误的输入上。
- `SecretData` 未按 `Data` 包裹键值对字符串、内层写成对象，或用 `String` 承载 Map。
- 默认命名空间硬造完整 ID、同栈引用错误命名空间输出，或指望栈更新原地改名／改类型／换命名空间。
- 调用方未指定取值限制却自行附加校验，或把 `NoEcho` 当作类型/格式校验。
- 对 Secret 用输入属性名或数据源详情做 `Fn::GetAtt`、用输入参数替代返回值，或把真实凭据写进模板／示例／输出。
