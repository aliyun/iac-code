# 云数据库 SelectDB 版

云数据库 SelectDB 版是实时数据仓库 SelectDB 在阿里云上的全托管服务，用于海量数据分析；产品能力与控制台操作见[产品指南](https://help.aliyun.com/zh/selectdb/)。

需要由 ROS 新建并管理单个实例时使用 `ALIYUN::SELECTDB::DBInstance`（[ROS 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-selectdb-dbinstance)）：它创建实例而非只读查询，依赖 VPC、交换机与可用区。本页只给选型判据；调用方已确定由栈新建时直接读[规划并创建 SelectDB 实例](knowledge://clouds/aliyun/products/selectdb/create-instance.md)落模板，字段与绑定细则只在该专题维护，不必回本页复核。

## 核心选型判据

- **复用还是新建**：仅连接或管理既有实例，或既有实例已够用（如短期分析验证）时复用不新建；需要由栈新建或配置实例时才声明该资源。
- **付费方式**：不能承诺固定购买时长（如短期分析验证）选按量付费 `Postpaid`，不填 `Period` 与 `UsedTime`；能承诺则选包年包月 `Prepaid`，两项必填并按创建专题的组合表核对合法组合。判据只来自字段条件，不代表价格或性能差异。
- **规格与版本**：`DBInstanceClass` 按需求核数与内存整档取官方固定捆绑规格，核数与内存不可拆开自定义，且是创建时输入、不支持原地更新；档位映射、可售性查证与容量不足时的迁移路径见[规划并创建 SelectDB 实例](knowledge://clouds/aliyun/products/selectdb/create-instance.md)。
- **网络**：已有 VPC/交换机由其他流程管理时复用，需统一编排时同栈创建；归属与可用区核对见创建专题。
- **变更既有实例**：已核实属性不支持原地栈更新，改配置走产品侧途径或新建实例加迁移，见[迁移 SelectDB 实例配置并保护既有实例](knowledge://clouds/aliyun/products/selectdb/migrate-configuration.md)。

## 按需专题与查阅边界

- **查阅边界**：已核实字段、输出与查证触发条件以创建专题为准，常规新建不重复查证；缺失、冲突、动态可售等例外见排查专题。
- 创建、连接或引用报错，或需确认版本、预付费时长来源差异时，读[SelectDB 实例常见故障与配置排查](knowledge://clouds/aliyun/products/selectdb/troubleshooting.md)按症状分诊；无报错且取值已定不读，不改既有实例不读迁移专题。
- 需要初始密码、白名单或连接地址输入时读[配置 SelectDB 访问与连接](knowledge://clouds/aliyun/products/selectdb/configure-access.md)。
- 条件创建、输出与类型映射见创建专题；其他通用写法见[ROS 原生模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)与[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)，产品间导航见[阿里云产品知识导航](knowledge://clouds/aliyun/products/index.md)。
