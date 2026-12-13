# 应用配置管理 ACM

应用配置管理 ACM 集中管理并推送应用配置，命名空间（Namespace）是配置隔离边界，通常按环境或业务（如生产、测试）各建一个。本页覆盖 `ALIYUN::ACM::Namespace`（创建）与 `DATASOURCE::ACM::Namespaces`（查询）两个已核实 ROS 类型，结论属模板与 schema 层面，云端行为需另行核实；其他 ACM 资源类型未核实，需要时查 ROS 官方资源目录，不得据此删除或限制模板中既有的其他资源。

## 核心选型：新建、复用还是变更

- 新建：需要新的配置隔离边界并由资源栈管理生命周期时，用 `ALIYUN::ACM::Namespace`。
- 复用：只读取已有命名空间信息时用 `DATASOURCE::ACM::Namespaces`（不创建、不修改、不纳管），引用已有命名空间时不要再声明创建资源。
- 变更：模板内调整取值或引用按下方资源说明完成；[存量迁移接管](knowledge://clouds/aliyun/products/acm/namespace-change-protection.md#存量命名空间纳入堆栈管理)、[栈内改名（含改变 `Name` 取值或更换参数引用）](knowledge://clouds/aliyun/products/acm/namespace-change-protection.md#变更决策路径)、[删除或移除时保留实例](knowledge://clouds/aliyun/products/acm/namespace-change-protection.md#删除与替换保护的边界)三类操作，动手前先读《命名空间配置变更与既有资源保护》对应小节。

## 读取与查询顺序

本页未覆盖的字段事实（命名约束、`Ref` 语义、更新行为等）按序查证：本页链接的官方资源文档 → ROS `GetResourceType`（按资源类型名查询）→ ROS 官方开发者参考；一个入口查不到或报网络/解析错误时直接换下一入口，不重试同一查询。无云端查询条件时以官方文档为准并说明未做云端核实；仍无结论则明示未核实、给出查询入口并保留模板既有字段，不凭记忆补约束、枚举或默认值。

## 命名空间资源 ALIYUN::ACM::Namespace

创建 ACM 命名空间，按环境隔离应用配置。官方文档：[ALIYUN::ACM::Namespace](https://help.aliyun.com/zh/ros/developer-reference/aliyun-acm-namespace#concept-2473472)。

- `Properties.Name`：String，必填，命名空间名称，官方标注允许更新；可写字面量或 `Ref` 引用已声明的 String 参数。长度、字符集等命名约束未核实。
- `Fn::GetAtt` 已核实输出：`NamespaceId`（命名空间 ID）、`Endpoint`（接入点）。`Ref` 的返回值语义未核实，需要输出时优先用 `Fn::GetAtt`。

## 命名空间列表数据源 DATASOURCE::ACM::Namespaces

查询 ACM 命名空间列表。官方文档：[DATASOURCE::ACM::Namespaces](https://help.aliyun.com/zh/ros/developer-reference/datasource-acm-namespaces#concept-086dee7)。

- 官方属性表只有 `RefreshOptions` 一个入参，没有按名称或 ID 过滤的查询参数；输出是列表，需自行挑选目标项。
- `Properties.RefreshOptions`：String，可选，栈更新时数据源的刷新策略，`Always`（每次栈更新均刷新）/ `Never`（栈更新时不刷新，官方默认值），完整取值以官方 `AllowedValues` 为准；可写枚举字面量或 `Ref` 引用 String 参数。默认 `Never` 时栈更新不重查，结果可能不含本次更新中新建的命名空间，需随栈刷新才显式写 `Always`；它不是创建时的查询开关，无此需求不补写默认值。
- `Fn::GetAtt` 已核实输出：`NamespaceIds`（ID 列表，常用于 Outputs）、`Namespaces`（详情列表）。列表项含 `NamespaceId`、`NamespaceName`（字符串）与 `Type`、`Quota`、`ConfigCount`（整数）：`Type=1` 为默认命名空间、`Type=2` 为自定义命名空间；`Quota` 是配置数上限，`ConfigCount` 是当前配置数，可用于容量判断、排查与配置迁移盘点。这些字段须先经 `Fn::GetAtt` 取得 `Namespaces` 再读取，不能直接作为 `Fn::GetAtt` 属性名；完整结构见官方数据源文档。

## 资源关系与依赖

- 数据源可独立查询，查到列表不代表已受栈管理；无待写属性时 `Properties` 为空对象。
- 同栈先创建后查询时，为数据源显式声明指向命名空间资源的 `DependsOn`（ROS 通用能力，见导航 ros-template.md）；它只保证执行顺序，查询返回内容取决于云端执行，不承诺即时一致性。
- 按环境控制创建或查询用 `Conditions` + `Fn::Equals` 比较环境参数；受条件控制的资源与引用它的输出使用同一 `Condition`，存在 `DependsOn` 关系的资源条件须兼容。

## 易错边界

- 类型与输出不可错配：单数 `ALIYUN::ACM::Namespace`（创建）输出 `NamespaceId`（单值）、`Endpoint`；复数 `DATASOURCE::ACM::Namespaces`（查询）输出 `NamespaceIds`、`Namespaces`（列表）。前缀 `ALIYUN::` 与 `DATASOURCE::` 不可互换，`Fn::GetAtt` 属性名须来自被取属性资源的已核实输出列表。
- 必填参数不设 `Default`，由调用方提供取值。ACM 命名空间名称参数的 `AssociationProperty` 取值离线材料未核实：用户未要求该元数据时不补写、不为此发起查询；确需填写时按「读取与查询顺序」查证，不得臆造（规范见导航 template-parameters.md、ros-template.md）。

## 导航

- [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)：条件部署、`DependsOn`、常用函数、Outputs 与 Label 等 ROS 通用规范。
- [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)：参数 Label、AssociationProperty 规范。
- [index.md](knowledge://clouds/aliyun/products/index.md)：产品知识总导航。
