# 云解析 PrivateZone（PVTZ）

云解析 PrivateZone 提供 VPC 内网域名解析：Zone 承载内网权威应答；转发规则把命中指定域名的请求经出站终端节点送往外部 DNS（IDC 自建或第三方解析），与入站终端节点配合实现混合云互通。按当前操作只读对应专题；仅标注“未核实”或需完整枚举时才查官方定义或 `GetResourceType`。

## 核心选型

- **权威还是转发**：自建内网记录用 `ALIYUN::PVTZ::Zone`，VPC 关联是独立资源 `ALIYUN::PVTZ::ZoneVpcBinder`，只建 Zone 不绑定 VPC 不生效；命中域名要交给外部 DNS 才用转发规则。取值、更新边界与绑定上限见[管理内网权威域名与 VPC 关联](knowledge://clouds/aliyun/products/pvtz/manage-private-zone.md)。
- **新建、只读复用还是存量入栈**：随栈新建或维护转发配置用 `ALIYUN::PVTZ::Rule`；只读取既有规则属性用 `DATASOURCE::PVTZ::Rule` 复用（不能创建或补齐规则，见[查询与复用既有转发规则](knowledge://clouds/aliyun/products/pvtz/query-forward-rule.md)）。承载在线解析的存量规则勿重复声明新建；全生命周期纳管先核实资源导入支持并显式配置 `DeletionPolicy: Retain`；`ZoneName`/`EndpointId`/`Type` 不可更新，未加保留保护不得直接改动，改动即替换。字段约束与迁移流程细节见[创建解析转发规则](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)“迁移与既有资源保护”。
- **依赖与顺序**：规则依赖已有出站终端节点（优先复用）；同栈前置资源用 `Ref`/`Fn::GetAtt` 让 ROS 推导顺序，无引用关系用 `DependsOn`。
- **条件化创建或查询**：资源与引用其 `Fn::GetAtt` 的输出用同一 `Condition`，未命中分支不得引用未创建的资源（写法见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)）。

## 相关页面与官方资料

- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：条件部署、常用函数、`DependsOn`；[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：参数必填性、AssociationProperty、分组；[产品索引](knowledge://clouds/aliyun/products/index.md)。
- 各资源的官方定义链接在对应专题结论旁；产品操作见[内网域名解析转发管理](https://help.aliyun.com/zh/dns/pvtz-forwarding-management)。
- `GetResourceType`/`ValidateTemplate` 等元数据调用偶发不可用属临时故障，如实说明，不据此判定类型不受支持或改猜字段。
