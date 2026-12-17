# 云数据库 SelectDB 版

云数据库 SelectDB 版是实时数据仓库 SelectDB 在阿里云上的全托管服务，用于海量数据分析；产品能力与控制台操作见[云数据库 SelectDB 版产品指南](https://help.aliyun.com/zh/selectdb/)。需要通过 ROS 创建并管理单个实例时，使用 `ALIYUN::SELECTDB::DBInstance`，该资源用于创建实例，不是只读查询；类型拼写以 [ROS 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-selectdb-dbinstance)为准，`SELECTDB` 为全大写，URL 路径中的小写 `selectdb` 只是链接路径，也不要按产品名写成混合大小写 `ALIYUN::SelectDB::DBInstance`；不要从其他数据库产品或 SelectDB 其他资源类型类推字段约束。实例依赖 VPC、交换机与可用区，并受付费方式、规格、引擎版本、缓存和访问配置约束；只连接或管理既有实例时复用现有实例信息，不要重复创建。

按当前决策读取对应专题，不为补字段清单读取全部专题：

- [规划并创建 SelectDB 实例](knowledge://clouds/aliyun/products/selectdb/create-instance.md)：必填属性、资源逻辑 ID 与绑定、网络依赖、付费方式条件选型、规格与版本选择。
- [配置 SelectDB 访问与连接](knowledge://clouds/aliyun/products/selectdb/configure-access.md)：初始密码、IP 白名单、连接地址输入与 `DBInstanceId`、`VpcConnectionString` 输出。
- [迁移 SelectDB 实例配置并保护既有实例](knowledge://clouds/aliyun/products/selectdb/migrate-configuration.md)：既有实例的更新支持判定、替换更新风险、数据与连接迁移及删除保护。
- [SelectDB 实例常见故障与配置排查](knowledge://clouds/aliyun/products/selectdb/troubleshooting.md)：创建、连接或引用报错的展开排查与查证边界。

通用模板与参数规范仅在需要对应通用写法时读取。

## 核心选型

- **对象与引用**：需求用「〈名称〉对应／为／使用某 ROS 资源类型（由栈新建或配置）」声明资源时，主语〈名称〉就是资源逻辑 ID，普通英文词（含导出、交付语义）也不例外；句右「〈产品〉的〈资源〉」只是类型指代，用于确定 `Type`，不是逻辑 ID 或参数前缀。资源键、按该逻辑 ID 拼接的参数与 `Fn::GetAtt` 第一元素绑定同一名称，细节见[创建专题](knowledge://clouds/aliyun/products/selectdb/create-instance.md)。
- **网络**：已有 VPC/交换机由其他流程管理时复用，需要统一编排网络时同栈创建；先核对交换机归属、可用区一致性和目标可用区可售性，再决定是否新建网络。
- **付费方式**：先判断能否承诺固定购买时长：不能确定或不愿承诺（例如时长不确定的短期分析验证）时选择按量付费 `Postpaid`，不填 `Period` 与 `UsedTime`；能承诺固定时长时选择包年包月 `Prepaid`，并核对周期与时长合法组合；该判据不代表价格或性能差异，条件选型见[创建专题](knowledge://clouds/aliyun/products/selectdb/create-instance.md)。
- **规格与版本**：查询最新实例规格，并确认目标地域、可用区与引擎版本可售；缓存范围和版本来源差异见创建专题。
- **访问与输出**：按需配置密码、白名单和连接地址；实例 ID 与 VPC 连接地址的读取方式见访问专题。
- **配置迁移**：想通过改模板变更既有实例的规格、缓存、密码或白名单，或栈更新因属性不支持更新而失败时，已核实属性的“允许更新”列均为否，不能按原地栈更新处理，判定、失败处置与替代路径见[配置迁移专题](knowledge://clouds/aliyun/products/selectdb/migrate-configuration.md)。

## 常见故障分诊

创建、连接或引用报错时，先按症状定位首查项，再进入专题核对细节：

- **付费方式与购买时长组合报错**：先判断能否承诺固定购买时长，再核对付费类型与周期时长搭配。
- **网络类报错**：先核对交换机归属与可用区一致。
- **规格类报错**：先确认目标可用区可售。
- **输入或输出引用报错**：先核对资源声明句主语〈名称〉是否原样用作逻辑 ID、句右类型指代是否被误作逻辑 ID，再核对类型拼写、属性绑定与输出属性。
- **连接失败**：先分查实例状态、白名单与网络路径。

## 查证入口

本页与专题已核实的固定结论不重复查询；固定字段、条件、输出或动态规格缺失、冲突时，先回读对应专题，仍无法核实时再查当前 [ROS 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-selectdb-dbinstance)。运行时症状、临时查询失败或重试边界按[SelectDB 实例常见故障与配置排查](knowledge://clouds/aliyun/products/selectdb/troubleshooting.md)处理。

## 相关导航

- [ROS 原生模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)
- [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)
- [阿里云产品知识导航](knowledge://clouds/aliyun/products/index.md)
