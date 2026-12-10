# 云数据库 MongoDB 版

云数据库 MongoDB 版（ApsaraDB for MongoDB）是完全兼容 MongoDB 协议的文档数据库，基于飞天分布式系统和高可靠存储引擎，提供多节点高可用架构、弹性扩容、容灾与备份恢复能力，面向非结构化、半结构化数据，常见于移动应用、物联网、游戏和社交等场景（[产品概述](https://help.aliyun.com/zh/mongodb/product-overview/what-is-apsaradb-for-mongodb)、[产品主页](https://help.aliyun.com/zh/mongodb/)）。本页是在 ROS 原生模板（`ROSTemplateFormatVersion: 2015-09-01`）中使用 MongoDB 资源的入口，按业务操作组织；具体配置判断见各专题。

导航：[产品知识导航](knowledge://clouds/aliyun/products/index.md) · [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md) · [模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)

## 核心选型：按业务操作选资源

- **新建副本集实例**用 `ALIYUN::MONGODB::Instance`：必填实例规格 `DBInstanceClass` 与存储 `DBInstanceStorage`；VPC 部署时 `VpcId`、`VSwitchId`、`ZoneId` 配套使用，指定前两者时 `ZoneId` 条件必填。计费、引擎与存储、节点拓扑、多可用区、克隆恢复等配置决策见[创建实例](knowledge://clouds/aliyun/products/mongodb/create-instance.md)。
- **复用已有实例或读取运行详情**用 `DATASOURCE::MONGODB::Instance`：按 `InstanceId` 只读查询一个已存在实例，不创建或修改云资源。`VpcId`、`VSwitchId`、`ZoneId`、`NetworkType` 及连接列表等网络与拓扑详情只能从该数据源输出获取，实例资源的 `Fn::GetAtt` 不含这些属性。查询条件、刷新策略与输出取值见[查询实例信息](knowledge://clouds/aliyun/products/mongodb/query-instance.md)。
- **多实例统一管理访问来源**用 `ALIYUN::MONGODB::GlobalSecurityIPGroup`：创建全局 IP 白名单模板（模板名称 `GlobalIgName` + IP 名单 `GlobalSecurityIpList`），不创建或修改实例，与实例资源无必需依赖，可单独声明；输出模板 ID `GlobalSecurityGroupId`。它与实例级白名单 `SecurityIPArray` 是不同层级的机制，选择与关联边界见[配置 IP 白名单](knowledge://clouds/aliyun/products/mongodb/ip-whitelist.md)。

## 关键操作判断

- **复用还是同栈新建**：只查询已有实例时仅声明 DATASOURCE，`InstanceId` 由参数传入；同栈新建并读取详情时，用实例资源的 `Fn::GetAtt` 输出 `DBInstanceId` 传入 DATASOURCE 的 `Properties.InstanceId`，再从 DATASOURCE 输出取值。`Ref` / `Fn::GetAtt` 引用自动形成隐式依赖，无需额外 `DependsOn`。
- **跨资源取值**：`Fn::GetAtt` 属性名必须逐字匹配目标资源自身的合法输出；实例与数据源的同类信息命名不同（实例 ID、存储、计费、TDE、状态等），对照表见[查询实例信息](knowledge://clouds/aliyun/products/mongodb/query-instance.md)，不得跨资源混用属性名。
- **白名单选型**：单实例独立名单直接写实例属性 `SecurityIPArray`；跨实例复用、统一维护用全局白名单模板。覆盖式更新机制、适用实例形态与地域限制等边界见[配置 IP 白名单](knowledge://clouds/aliyun/products/mongodb/ip-whitelist.md)。
- **描述与 schema 不一致的字段**：个别字段的产品描述与 `AllowedValues` 不一致（如订阅时长、只读节点数），显式取值前以目标官方 schema 核对，详见[创建实例](knowledge://clouds/aliyun/products/mongodb/create-instance.md)。

## 约束核实与查询顺序

本页与专题的字段约束依据官方资源文档及 ROS 资源目录 / GetResourceType 属性摘要整理；标注“摘录不完整”的细节表示官方摘录被截断，不代表完整约束。任务必需但此处未覆盖的细节（嵌套子字段、`Ref` 返回值、枚举完整语义等），按顺序核实：本页与专题 → `ROS/GetResourceType` 获取目标资源 schema → 对应官方文档页；仍无法确认时如实说明，不写入未经核实的取值，也不凭 API/SDK 参数推断 ROS 属性层级。模板语法校验（如 `ROS/ValidateTemplate`）通过不代表规格库存、账号权限或配额可用，这些需实际部署验证。
