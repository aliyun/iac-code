# SAE 保密字典（Secret）常见故障与配置排查

创建 `ALIYUN::SAE::Secret` 时按[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sae-secret)核对字段和输出。命名空间引用见[命名空间参数绑定与输出核对](knowledge://clouds/aliyun/products/sae/sae-namespace-binding-and-outputs.md)，字段缺失或版本差异见[字段核对入口](knowledge://clouds/aliyun/products/sae/schema-lookup.md)。

## 用途与边界

`ALIYUN::SAE::Secret` 是创建型资源，由栈在命名空间内新建与配置保密字典，不能用只读数据源代替，也不替代命名空间资源或应用部署。创建成功不等于凭据已生效：应用侧引用方式不在资源定义内，按[SAE 官方文档](https://help.aliyun.com/zh/sae/)的镜像部署说明核实，不臆造应用侧属性。凭据由调用方通过敏感参数传入。为承载 `SecretData` 的参数设置 `NoEcho: true`，不在模板、示例、默认值或输出中写入真实凭据。只读查询已有 Secret 的数据源类型本库未覆盖，按[字段核对入口](knowledge://clouds/aliyun/products/sae/schema-lookup.md)查 ROS 资源目录与 `GetResourceType`。

## 命名空间依赖与标识

- `NamespaceId` 必填，目标命名空间必须先存在。同栈新建用 `ALIYUN::SAE::Namespace` 的 `NamespaceId` 输出传入，既给标识也建立先创建后使用的依赖；复用已有由参数或 `DATASOURCE::SAE::Namespace` 提供标识。最短局部片段：

```json
"NamespaceId": {"Fn::GetAtt": ["<命名空间资源逻辑ID>", "NamespaceId"]}
```

- 默认命名空间只填地域 ID（如 `"NamespaceId": "cn-beijing"`），不拼 `RegionId:LogicalId` 复合标识，也不必先创建命名空间资源；自定义命名空间填其自身 ID，地域与资源栈一致。命名空间不存在或地域不匹配先按入口命名空间专题核对标识（数据源 `BelongRegion` 可核对地域归属）。命名空间短版 ID 的字符/长度约束不适用于 Secret 的 `NamespaceId`。

## 创建约束与参数接线

依据官方资源页「必须／允许更新／约束」列：`NamespaceId`、`SecretName`、`SecretType`、`SecretData` 四项均必填，缺任一项即不满足定义；不因数据源查询属性可选而放松创建输入。

- 类型：`NamespaceId`、`SecretName`、`SecretType` 为 String；`SecretData` 为 Map，承载参数用 `Json` 不能用 `String`（[Parameters](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- `SecretType`：双匹配对应的已核实取值为 `kubernetes.io/dockerconfigjson`（含 `kubernetes.io/` 前缀）。这是属性取值，不是参数取值限制：调用方未要求外部输入时可在属性中写该字面值；明确要求参数化或外部输入逐项引用时用 `Ref` 接对应必填参数，不改写为字面值，也不据此派生 `AllowedValues` 或 `Default`。其他取值或材料形态见[镜像鉴权材料形态选型](knowledge://clouds/aliyun/products/sae/sae-secret-image-auth-material-selection.md)。
- `SecretName`：必须字母开头，数字或下划线开头必不满足。资源页允许字母、数字、下划线组合；`GetResourceType` 摘要 `AllowedPattern` 为 `^[a-zA-Z][a-zA-Z0-9_-]*$`（另含连字符）。两处不一致取更严格交集（字母开头＋字母数字下划线），属已核实结论，不必再查 schema；连字符可能过 schema 校验但资源页未列，确需先查官方定义；长度上限摘录未给出，需要时查 schema。该约束只属于 `SecretName`，不加到 `NamespaceId`，也不套用短版 ID 的 20 字符、仅小写字母数字约束。
- `SecretData`：外层 Map 用 `Data` 键包裹键值对字符串（k/v 均按字符串填写），即序列化后的 JSON 对象字符串，不是嵌套对象。常见错误：键值对平铺、缺 `Data` 外层、`Data` 写成对象、整段塞进 `String` 参数；写进 JSON 模板时内层引号按 JSON 规则转义（资源页示例排版未转义）。配置项 `Data` 直接写键值对象，Secret 多一层 `Data` 包裹字符串，不可互换（[配置项专题](knowledge://clouds/aliyun/products/sae/sae-configmap-selection-and-change.md)）。最短局部片段（属性节选，非完整模板、非凭据）：

```json
"SecretData": {"Data": "{\"k1\":\"v1\", \"k2\":\"v2\"}"}
```

- 绑定：参数类型按绑定属性确定，属性名按官方拼写固定；调用方显式给出的参数名或引用表达式原样接线，同一输入只对应一个来源；业务属性不误绑到另一资源的输入，下游引用指向本资源输出。
- 必填参数不设 `Default`。按[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)设置 `AssociationProperty`、`Label` 和分组。敏感参数必须设置 `NoEcho: true`，即使调用方未点名也要保留。若限定字段清单与敏感信息保护冲突，先澄清再交付。`NoEcho` 只遮蔽回显，不能加密、校验格式或扩大支持用途。
- 参数级校验按调用方明确要求设置 `AllowedValues`、`AllowedPattern` 或 `MaxLength`，保留指定的完整取值范围。资源页「当前支持」单值与 schema 宽枚举不是调用方取值限制，不据此补写校验；调用方点名限制却未列举取值时，查该属性当前 schema 的完整 `AllowedValues` 原样照抄（[字段核对入口](knowledge://clouds/aliyun/products/sae/schema-lookup.md)），取不到标未确认。
- 依赖：同栈先建命名空间再建 Secret；无直接引用时按需 `DependsOn`（[资源（Resources）](https://help.aliyun.com/zh/ros/user-guide/resources)）。条件、模板头等通用 ROS 规则按调用方要求与官方文档执行。

## 输出引用

`Fn::GetAtt` 可用输出仅 `SecretId`（Secret 实例 ID）与 `NamespaceId`（所在命名空间 ID），逻辑 ID 必须指向 Secret 资源本身；要实例 ID 取 `SecretId`，不用 `Ref` 或输入参数代替。不引用 `SecretName`、`SecretData`、`SecretType` 等输入属性或命名空间数据源详情字段；`Ref` 返回值现有摘录未覆盖，使用前查官方定义。

## 变更与更新

轮换凭据、改名、改类型、迁移命名空间或更新未生效时，查[凭据轮换、改名与替换保护](knowledge://clouds/aliyun/products/sae/sae-secret-change-and-replacement.md)。

## 未覆盖字段

`dockerconfigjson` 内层键名、非用户名/密码的镜像鉴权材料是否支持、应用侧引用与凭据生效联动、名称长度上限、`Ref` 返回值、输出 `NamespaceId` 是否带地域前缀均不在资源页摘录内，按[字段核对入口](knowledge://clouds/aliyun/products/sae/schema-lookup.md)查官方定义或 `GetResourceType`，或按[SAE 官方文档](https://help.aliyun.com/zh/sae/)的镜像部署说明核实，未确认前不臆造键名、应用属性或「更新即生效」结论。其他产品的凭据资源（如 KMS Secret）不是本类型的定义依据。
