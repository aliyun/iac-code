# 云解析 PrivateZone（PVTZ）

云解析 PrivateZone 提供 VPC 内网域名解析：Zone 承载内网权威应答；转发规则把命中指定域名的请求经出站终端节点送往外部 DNS（IDC 自建或第三方解析），与入站终端节点配合实现混合云互通。本页是产品入口，只保留选型与导航；字段细节、完整约束与操作边界见同目录专题，需要完整枚举时才查官方定义或 `GetResourceType`。

## 核心选型

- **权威还是转发**：自建内网记录用 `ALIYUN::PVTZ::Zone`，VPC 关联是独立资源 `ALIYUN::PVTZ::ZoneVpcBinder`，只建 Zone 不绑定 VPC 不生效；命中域名要交给外部 DNS 才用转发规则。取值、更新边界与绑定上限见[管理内网权威域名与 VPC 关联](knowledge://clouds/aliyun/products/pvtz/manage-private-zone.md)。
- **随栈新建还是只读复用**：同一模板按环境或开关在随栈新建 `ALIYUN::PVTZ::Rule` 与只读复用 `DATASOURCE::PVTZ::Rule` 之间二选一；条件互斥且覆盖全部允许取值，下游同名属性用 `Fn::If` 在两支之间取值，详见[查询与复用既有转发规则](knowledge://clouds/aliyun/products/pvtz/query-forward-rule.md)“选型与条件分支判定”。
- **存量规则与替换风险**：存量规则勿重复声明新建，纳管先核实资源导入支持并显式配置 `DeletionPolicy: Retain`；`ZoneName`/`EndpointId`/`Type` 不可更新，改动按替换处理，字段约束与迁移流程见[创建解析转发规则](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)。
- **依赖与顺序**：规则依赖已有出站终端节点（优先复用）；同栈前置资源用 `Ref`/`Fn::GetAtt` 让 ROS 推导顺序，无引用关系用 `DependsOn`。

## 相关页面与官方资料

- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：条件部署、常用函数、`DependsOn`；[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：参数必填性、AssociationProperty、分组；[产品索引](knowledge://clouds/aliyun/products/index.md)。
- 各资源的官方定义链接在对应专题结论旁；产品操作见[内网域名解析转发管理](https://help.aliyun.com/zh/dns/pvtz-forwarding-management)。
