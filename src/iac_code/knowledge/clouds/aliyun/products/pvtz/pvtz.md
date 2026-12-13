# 云解析 PrivateZone（PVTZ）

云解析 PrivateZone 提供阿里云 VPC 内的内网域名解析。其转发管理能力把 VPC 内命中指定域名的 DNS 请求，经出站终端节点转发到外部 DNS 系统（如 IDC 自建 DNS、第三方解析服务），配合入站终端节点实现混合云场景下云上与云下 DNS 解析互通。本页覆盖 ROS 原生模板中的两类资源：创建解析转发规则（`ALIYUN::PVTZ::Rule`）与查询既有转发规则（`DATASOURCE::PVTZ::Rule`）。其他 PVTZ 资源（Zone 本体、VPC 关联、解析端点等）本页未覆盖，涉及时先查官方资源目录或 ROS `GetResourceType` 核实类型与字段。

## 核心选型

- **新建还是复用**：规则尚不存在、转发配置要随资源栈创建和更新维护时，用 `ALIYUN::PVTZ::Rule` 创建，全部必填输入、更新边界与目标 IP 限制见[创建解析转发规则](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)；规则已存在、只需只读查询存量规则并把属性供输出或其他资源引用时，用 `DATASOURCE::PVTZ::Rule`，输入、输出与刷新策略见[查询与复用既有转发规则](knowledge://clouds/aliyun/products/pvtz/query-forward-rule.md)。数据源只读，不创建、不修改规则，不能补齐不存在的规则。
- **存量规则入栈**：控制台已手工创建、正在承载解析的规则不要重复声明新建——只读复用走数据源，全生命周期管理须先核实资源导入支持并显式配置保留保护；导入核实、`DeletionPolicy` 语义与不可更新字段的迁移流程见[创建解析转发规则](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)“迁移与既有资源保护”。
- **端点复用与同栈创建**：转发规则依赖已存在的出站终端节点，优先复用既有端点；以参数传入既有端点 ID 时，其存在性由调用方保证，模板无法校验。同栈创建前置资源时，经 `Ref`/`Fn::GetAtt` 引用会由 ROS 自动推导创建顺序；无直接引用关系的先后顺序用 `DependsOn` 显式声明。
- **条件化创建或查询**：按环境或开关决定规则是否创建、是否查询时，资源与引用其 `Fn::GetAtt` 结果的输出使用同一条件，未命中分支不得引用未创建的资源（写法见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)）；数据源侧用法见[查询与复用既有转发规则](knowledge://clouds/aliyun/products/pvtz/query-forward-rule.md)。

## 关键约束

- 规则创建后须通过“生效范围设置”关联 VPC 才在该 VPC 内生效；出站终端节点必须与关联 VPC 同地域，否则转发规则无法正常解析（[产品指南](https://help.aliyun.com/zh/dns/pvtz-forwarding-management)）。生效范围设置与删除顺序见[创建解析转发规则](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)。

## 相关页面

- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：条件部署、常用函数、`DependsOn`。
- [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：参数必填性、AssociationProperty、分组。
- [产品索引](knowledge://clouds/aliyun/products/index.md)。

## 官方资料

- [ALIYUN::PVTZ::Rule 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-rule#concept-3180cf4)
- [DATASOURCE::PVTZ::Rule 资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-pvtz-rule)
- [内网域名解析转发管理](https://help.aliyun.com/zh/dns/pvtz-forwarding-management)
