# 应用配置管理 ACM

应用配置管理 ACM（Application Configuration Management）在分布式架构中集中管理和推送应用配置，提供配置变更、历史版本管理、灰度发布与变更审计等能力（[什么是 ACM](https://help.aliyun.com/document_detail/59953.html)）。命名空间（Namespace）是配置的隔离与容量单位：账号自带默认命名空间，也可按环境或业务另建自定义命名空间，配置数上限与当前配置数按命名空间统计。配置的发布、订阅与运行时读写属于 ACM 控制台与 SDK 能力；ROS 侧已核实的两类资源只负责命名空间的创建与盘点，本页未核实其他 ACM 资源类型。

选型提示：官方产品文档标注 ACM 已进入下线状态，配置管理相关需求由 MSE Nacos 承接（同上来源）。新建配置中心场景应先评估 MSE Nacos；维护既有 ACM 资源栈时，仍按本页资源约束编写模板。

## 核心选型

- **已有命名空间够用**：把命名空间 ID 或接入点作为参数由调用方传入，或只声明数据源做盘点，不要为了「确保存在」再声明创建资源；默认命名空间由账号自带，不要用创建资源去「补」。创建与复用的判断见[创建与复用 ACM 命名空间](knowledge://clouds/aliyun/products/acm/manage-namespaces.md)。
- **需要新的隔离单元**：声明 `ALIYUN::ACM::Namespace`（[资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-acm-namespace#concept-2473472)），唯一必填属性 `Name`（String）由调用方给值；名称输入、输出取值与条件部署见上述创建专题。
- **盘点命名空间或核对容量**：声明 `DATASOURCE::ACM::Namespaces`（[资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-acm-namespaces#concept-086dee7)），只读数据源，不创建也不修改命名空间，没有按名称或 ID 过滤的入参，只能取全量清单；刷新策略与容量判断见[查询 ACM 命名空间清单](knowledge://clouds/aliyun/products/acm/query-namespaces.md)。
- **同栈先建后查**：两类资源可以共存，数据源须对创建资源显式声明 `DependsOn` 并保持条件相容，顺序与一致性取舍见创建专题。

## 关键约束

- 单数 `ALIYUN::ACM::Namespace`（创建）与复数 `DATASOURCE::ACM::Namespaces`（查询）是不同资源类型，`ALIYUN::` 与 `DATASOURCE::` 前缀不可混用，也不能互相替代。
- 输出属性按资源归属：`NamespaceId`（单值）、`Endpoint` 仅属于创建资源；`NamespaceIds`（列表）、`Namespaces`（详情列表）仅属于数据源，数据源不返回接入点。`Fn::GetAtt` 的属性名必须来自被取属性资源的官方返回值列表。
- 两类资源 `Ref` 的返回值语义均未核实：需要输出时优先用 `Fn::GetAtt` 取上述已核实属性；确需 `Ref` 时先查官方 schema 确认。
- ROS 层级以资源 schema 为准：区分 `Properties`、配置对象与列表项，不得凭字段名或 API/SDK 参数推断 ROS 层级。
- 本页约束只适用于上述两个类型；其他 ACM 资源类型需查 ROS 官方资源目录确认，修改既有模板时不得据此增删非目标资源。
- 离线只证明模板语法与字段引用；云端库存、权限、部署结果与运行时健康不在证明范围内，不得宣称已验证。

## 字段查证与临时故障重试

1. 优先使用本页、专题与随任务提供的离线官方产品资料。
2. 字段未覆盖或怀疑存在版本差异时，用 ROS `GetResourceType` 获取目标资源官方 schema，官方文档检索作补充。schema 与官方资源文档都未列出的查询入参、输出属性、命名约束、`AssociationProperty` 取值一律按未核实处理：在交付说明中明示，不得凭记忆写入或臆造取值。
3. 元数据 “temporarily unavailable”、DNS 解析失败、超时等临时错误：短暂等待后对同一调用重试一次；仍失败则如实报告临时故障，回退到已核实的离线知识继续编写并标注未核实项。不得把临时故障当作 API 不支持，也不得据此臆造字段。

## 共享规范与导航

- ROS 通用模板能力（条件部署、`DependsOn`、常用函数、Outputs 与 Label 规范）：[ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)
- 模板参数规范（Label、AssociationProperty 等）：[template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)
- 产品知识与专题导航：[index.md](knowledge://clouds/aliyun/products/index.md)

## 官方来源

- 什么是 ACM（产品能力与下线公告）：https://help.aliyun.com/document_detail/59953.html
- `ALIYUN::ACM::Namespace`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-acm-namespace#concept-2473472
- `DATASOURCE::ACM::Namespaces`：https://help.aliyun.com/zh/ros/developer-reference/datasource-acm-namespaces#concept-086dee7
