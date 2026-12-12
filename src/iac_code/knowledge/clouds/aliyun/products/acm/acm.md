# 应用配置管理 ACM

应用配置管理 ACM 用于集中管理与推送应用配置，命名空间（Namespace）是配置隔离的边界，常按环境或业务（如生产、测试）分别创建。在 ROS 原生模板中，本页覆盖两个已核实的资源类型：用 `ALIYUN::ACM::Namespace` 创建命名空间，用 `DATASOURCE::ACM::Namespaces` 查询命名空间列表。其他 ACM 资源类型未核实，需要时查询 ROS 官方资源目录，不得据此删除或限制模板中既有的其他资源。本页结论限于模板编写与离线语法校验，不宣称云端库存、权限、部署或运行时结果已验证。

## 核心选型：新建、复用还是变更

- 需要新的配置隔离边界、由资源栈管理其生命周期时，用 `ALIYUN::ACM::Namespace` 创建；创建得到的是新实例，有自己的 `NamespaceId` 与 `Endpoint`。
- 只需读取已有命名空间信息时，用 `DATASOURCE::ACM::Namespaces`。数据源不创建、不修改、不纳管命名空间，查询到列表也不代表资源已受栈管理；查询或引用已有命名空间时不要再声明创建资源。
- 迁移接管存量命名空间或在栈内改名属于变更决策：`Name` 官方标注允许更新，但是否原地生效、是否触发替换、`NamespaceId` 与 `Endpoint` 是否变化均未核实，「允许更新」不等于「改名原地安全」。先按[命名空间配置变更与既有资源保护](knowledge://clouds/aliyun/products/acm/namespace-change-protection.md)核实与评估，再决定是否在栈内直接修改。

## 读取与查询顺序

- 只在既有模板内修改 ACM 属性的取值或引用（例如把 `Name` 改为 `Ref` 另一个已声明的 String 参数）：模板编辑本身本页信息已足够，不必读变更专题；这类编辑不新增资源、参数、Conditions 或 Outputs，也不顺带改动其他资源的既有字段。但若编辑改变了 `Name` 的取值，实际应用栈更新前仍须按[变更专题](knowledge://clouds/aliyun/products/acm/namespace-change-protection.md)评估改名影响与存量资源保护。
- 涉及改名影响、存量迁移接管、删除或替换保护：读[变更专题](knowledge://clouds/aliyun/products/acm/namespace-change-protection.md)，不要只凭本页下结论。
- 本页未覆盖的字段事实（命名约束、`Ref` 语义、`Name` 更新是否替换等）按序查证：本页链接的官方资源文档 → ROS `GetResourceType`（按资源类型名查询）→ ROS 官方开发者参考。一个入口查不到或文档检索工具报网络/解析错误，直接换下一入口，不重试同一查询；无云端查询条件时以官方文档为准并说明未做云端核实。仍无结论时明示未核实并给出查询入口，保留模板既有字段，不凭记忆补约束、枚举或默认值。
- ROS 通用规范（条件部署、`DependsOn`、常用函数、Outputs 与 Label）见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)，本页与专题不重复其内容。

## 命名空间资源 ALIYUN::ACM::Namespace

用途：创建 ACM 命名空间，按环境隔离应用配置。官方文档：[ALIYUN::ACM::Namespace](https://help.aliyun.com/zh/ros/developer-reference/aliyun-acm-namespace#concept-2473472)。

- `Properties.Name`：String，必填，命名空间名称，官方标注允许更新。可由字面量或 `Ref` 引用已声明 String 参数提供，取值由调用方给出。长度、字符集等命名约束离线材料未覆盖，按「读取与查询顺序」查证，不得臆造限制或取值。
- `Fn::GetAtt` 已核实输出：`NamespaceId`（命名空间 ID）、`Endpoint`（命名空间接入点）。对该资源使用 `Ref` 的返回值语义未核实；需要输出时优先用 `Fn::GetAtt` 取上述已核实属性，或查官方 schema 确认后再用 `Ref`。
- 改名、迁移与删除保护的影响评估、过渡方案和下游核对清单见[命名空间配置变更与既有资源保护](knowledge://clouds/aliyun/products/acm/namespace-change-protection.md)；应用改变 `Name` 取值的栈更新前先按该页核实与评估。

## 命名空间列表数据源 DATASOURCE::ACM::Namespaces

用途：查询 ACM 命名空间列表。官方文档：[DATASOURCE::ACM::Namespaces](https://help.aliyun.com/zh/ros/developer-reference/datasource-acm-namespaces#concept-086dee7)。

- 官方属性表仅列出 `RefreshOptions` 一个入参，无按名称或 ID 过滤的查询参数；输出是列表，需自行从列表挑选目标项，不要凭记忆添加未核实的查询参数。
- `Properties.RefreshOptions`：String，可选，资源栈更新时数据源的刷新策略，取值 `Always`（每次栈更新均刷新）/ `Never`（栈更新时不刷新），官方默认值 `Never`，取值范围以官方 `AllowedValues` 为准。默认 `Never` 时栈更新不重查，结果可能不含本次更新中新建的命名空间；需随栈更新刷新时显式写 `Always`。它不是创建时的查询开关；遵循属性最小化，不主动补默认值，仅当用户要求控制栈更新时的刷新行为再写入。可写枚举字面量或用 `Ref` 引用 String 参数，实际取值须落在 `Always` / `Never` 内。
- `Fn::GetAtt` 已核实输出：`NamespaceIds`（ID 列表，常用于 Outputs）、`Namespaces`（详情列表）。列表项含 `NamespaceId`、`NamespaceName`（字符串）与 `Type`、`Quota`、`ConfigCount`（整数）：`Type=1` 为默认命名空间、`Type=2` 为自定义命名空间；`Quota` 是配置数上限，`ConfigCount` 是当前配置数，可用于容量判断、排查与配置迁移盘点。列表项字段须先经 `Fn::GetAtt` 取得 `Namespaces` 再读取，不能直接作为 `Fn::GetAtt` 属性名；完整结构见官方数据源文档。

## 资源关系与依赖

- 数据源可独立查询已有命名空间，无需同栈声明创建资源。
- 同栈先创建后查询时，为数据源显式声明指向命名空间资源的 `DependsOn`，保证创建先于查询（ROS 通用能力，见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)，非 ACM 专有字段）；数据源无待写属性时 `Properties` 为空对象。`DependsOn` 仅保证执行顺序，查询实际返回内容取决于云端执行，不承诺查询结果的即时一致性。
- 按环境控制创建或查询时，用 `Conditions` + `Fn::Equals` 比较环境参数；受条件控制的资源与引用它的输出使用同一 `Condition`，存在 `DependsOn` 关系的资源条件须兼容。

## 易错边界

- 单数 `ALIYUN::ACM::Namespace`（创建）与复数 `DATASOURCE::ACM::Namespaces`（查询）是不同资源类型，前缀 `ALIYUN::` 与 `DATASOURCE::` 不可混用。
- 输出归属：`NamespaceId`（单值）、`Endpoint` 仅属于命名空间资源；`NamespaceIds`（列表）、`Namespaces` 仅属于数据源。`Fn::GetAtt` 属性名必须来自被取属性资源的已核实输出列表。
- 必填参数不设 `Default`，由调用方提供取值。ACM 命名空间名称参数的 `AssociationProperty` 取值离线材料未核实（共享规范高频参考表无 ACM 条目），需要时查 ROS 官方文档确认，不得臆造（参数与输出 Label 规范见 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md) 与 ros-template.md）。

## 导航

- [命名空间配置变更与既有资源保护](knowledge://clouds/aliyun/products/acm/namespace-change-protection.md)：迁移接管、栈内改名、删除/替换保护与下游核对清单。
- [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)：条件部署、`DependsOn`、常用函数、Outputs 与 Label 等 ROS 通用规范。
- [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)：参数 Label、AssociationProperty 规范。
- [index.md](knowledge://clouds/aliyun/products/index.md)：产品知识总导航。

属性完整定义、默认值与更新行为以上文官方资源文档和 ROS `GetResourceType` 为准。
