# SAE 命名空间配置项：选型与变更条件

本专题属于 [SAE 产品入口](knowledge://clouds/aliyun/products/sae/sae.md)，承接入口的 ConfigMap 分流；命名空间隔离、只读查询、批量盘点与迁入保护先回入口分流，本页不重复。SAE 产品说明将配置管理列为平台能力（[什么是 Serverless 应用引擎](https://help.aliyun.com/zh/sae/product-overview/what-is-serverless-app-engine)），本页处理其中命名空间配置项的 ROS 选型、依赖与变更边界。

## 何时采用

- **选用**：目标命名空间已确定，且键值配置需要由 ROS 栈创建并持续维护时，用 `ALIYUN::SAE::ConfigMap`。官方定义该类型用于在指定命名空间中创建 ConfigMap 实例（[ALIYUN::SAE::ConfigMap 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sae-configmap)）。
- **不选用**：只做环境隔离、命名空间查询或批量盘点时，沿用[SAE 产品入口](knowledge://clouds/aliyun/products/sae/sae.md)的 Namespace 分流；只读需求用数据源满足，需要栈创建并维护配置实例时只读数据源不能满足。不要虚构 `DATASOURCE::SAE::ConfigMap`；本知识库未核实该类型。
- **职责边界**：`ALIYUN::SAE::Namespace` 管理运行环境与命名空间生命周期，不因此自动创建键值配置；`ALIYUN::SAE::ConfigMap` 管理配置项实例，不替代命名空间，也不承担应用部署。
- **存量接管**：控制台已创建、应用正在引用的配置项要改由 ROS 栈维护，或迁移时顺带改名、换命名空间，先读[存量 SAE 配置项迁入栈管理与替换保护](knowledge://clouds/aliyun/products/sae/sae-configmap-import-and-protection.md)；导入支持未核实前不得新建同名资源冒充接管。
- **凭据另分流**：私有镜像仓库鉴权等凭据继续按[SAE 保密字典（Secret）常见故障与配置排查](knowledge://clouds/aliyun/products/sae/sae-secret-troubleshooting.md)处理。配置项是否加密、是否适合存敏感数据不在本资源定义内，不互相推断。

## 创建前逐项核对

依据 [ALIYUN::SAE::ConfigMap 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sae-configmap)：

- `Data`（Map，必填，允许更新）：ConfigMap 键值对数据，JSON 格式；模板中直接写键值对象，常见示例形如 `{"k1":"v1","k2":"v2"}`，示例不是键名或取值白名单，完整定义以官方资源页为准。官方模板示例将 `Json` 参数直接 `Ref` 到 `Properties.Data`，参数示例值即上述键值对象；属性约束栏出现的 `{"Data":"..."}` 排版不表示模板中要再加一层 `Data` 键，也不要套用 `ALIYUN::SAE::Secret` 中 `SecretData` 以 `Data` 键包裹字符串的格式。
- `NamespaceId`（String，必填，不允许更新）：ConfigMap 实例所在命名空间 ID，必须指向已确定的目标命名空间。不要把命名空间短版 ID 的长度或小写约束套到这里。
- `Name`（String，必填，不允许更新）：ConfigMap 实例名称；仅允许数字、字母和下划线（`_`）组合，且必须以字母开头。
- `Description`（String，可选，允许更新）：描述信息；不可输入空格，且不超过 255 个字符。

## 依赖与参数接线

- **命名空间依赖**：同栈创建命名空间时，`NamespaceId` 引用 `ALIYUN::SAE::Namespace` 的 `Fn::GetAtt` 输出，形成先建命名空间、再建配置项的依赖；复用已有命名空间时由调用方传入实际 ID，或经 `DATASOURCE::SAE::Namespace` 查询后引用。标识写法与查询边界见[复用与查询已有 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)，新建约束见[创建 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-create.md)。
- **输入类型对应**：`Name`、`NamespaceId` 为字符串，对应 ROS 参数用 `String`；`Data` 为对象，对应参数用 `Json`。外部输入逐项绑定到资源属性，同一输入不重复建参数；参数名与属性名是两个命名域，逐项核对方法见[SAE 命名空间参数绑定与输出引用核对](knowledge://clouds/aliyun/products/sae/sae-namespace-binding-and-outputs.md)。
- **必填参数不要写成 `Required: true`**：调用方所说的「必填参数」由不设置 `Default` 表达；`Required` 仅影响控制台前端展示、不参与参数校验（[Parameters](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。不要因调用方需求中出现「必填」就额外写 `Required: true`。
- `NoEcho` 只遮蔽回显，不是加密、类型或格式校验；是否使用由调用方要求决定，不用它替代资源返回值。

## 变更条件

- **可更新**：`Data`、`Description`。栈更新前确认改动确实落在对应属性，且新值仍满足 JSON 键值格式与描述约束。
- **不可更新**：`NamespaceId`、`Name`。更换命名空间或修改名称不是原地更新；先按新建或替换规划，用更改集预览替换、删除与下游引用影响，再执行变更（[CreateChangeSet](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-createchangeset)、[资源（Resources）](https://help.aliyun.com/zh/ros/user-guide/resources)）。官方摘录未给出具体替换语义，未确认前不写成「自动重建」或「必然失败」。
- 存量实例迁入栈、改名、换命名空间或需要保护旧实例时，转[存量 SAE 配置项迁入栈管理与替换保护](knowledge://clouds/aliyun/products/sae/sae-configmap-import-and-protection.md)；`DeletionPolicy` 位于资源级，不写入 `Properties`，导入与替换前的核实在该页执行。

## 输出引用与生效边界

官方 `Fn::GetAtt` 输出只有两项：

- `ConfigMapId`：ConfigMap 实例 ID，用于下游引用配置项实例。
- `NamespaceId`：ConfigMap 实例所在命名空间 ID，用于确认归属命名空间。

最短局部片段（输出节选，非完整模板）：

```json
{"Fn::GetAtt": ["<ConfigMap资源逻辑ID>", "ConfigMapId"]}
```

- 不要对本资源引用 `Name`、`Data`、`Description` 等输入属性；也不要用输入参数、资源自身或命名空间数据源的详情字段替代本资源返回值。`Ref` 返回值未被现有官方摘录覆盖，使用前按[SAE 资源字段核对与查询入口](knowledge://clouds/aliyun/products/sae/schema-lookup.md)核实。
- `ConfigMapId` 与 `NamespaceId` 只是标识引用。创建或输出成功不代表目标应用已引用、已挂载或已加载配置；应用引用与生效方式见[管理和使用配置项（K8s ConfigMap）](https://help.aliyun.com/zh/sae/manage-and-use-configuration-items-k8s-configmap)，不推断自动挂载、自动加密、自动部署或自动刷新。

## 易错边界

- 目标命名空间未确定就先建配置项，或把命名空间查询、盘点、导入当成配置项已创建。
- 漏掉必填的 `Data`、`Name`、`NamespaceId`，把 `Data` 当字符串，或把可选 `Description` 当必填。
- `Name` 以数字或下划线开头、包含字母数字下划线以外的字符；`Description` 含空格或超过 255 个字符。
- 把「必填参数」写成 `Required: true`，而不是保留无 `Default` 的参数声明。
- 期望修改 `Name` 或 `NamespaceId` 可以原地完成，未预览替换影响就更新栈。
- 存量配置项未核实导入支持就新建同名资源冒充接管，或未核对应用引用与保留安排就删除旧配置。
- 把 `ConfigMapId` 返回当成应用已加载配置，或把配置项、命名空间、保密字典、NLB 绑定的职责混用。
- 对本资源引用未列出的输出属性，或凭字段相似性套用 Secret、命名空间短版 ID 或其他资源的约束。

本页必填项、命名与描述约束、更新范围、`Data` 模板写法与输出列表已对照 [ALIYUN::SAE::ConfigMap 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sae-configmap) 核实；官方页面更新、字段截断或出现本页未列字段时，再按[SAE 资源字段核对与查询入口](knowledge://clouds/aliyun/products/sae/schema-lookup.md)继续核对。
