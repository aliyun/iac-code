# 云数据库 SelectDB 版

云数据库 SelectDB 版是实时数据仓库 SelectDB 在阿里云上的全托管服务，用于海量数据分析；产品能力与控制台操作见[产品指南](https://help.aliyun.com/zh/selectdb/)。

需要由 ROS 新建并管理单个实例时使用 `ALIYUN::SELECTDB::DBInstance`（约束出处：[ROS 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-selectdb-dbinstance)）：它创建实例而非只读查询，依赖 VPC、交换机与可用区。

## 新建或复用

- **复用还是新建**：仅连接或管理既有实例，或既有实例已够用（如短期分析验证）时复用不新建；需要由栈新建或配置实例时才声明该资源。
- **付费方式**：不能承诺固定购买时长选按量付费 `Postpaid`，能承诺固定购买时长选包年包月 `Prepaid`。判据只代表能否承诺固定时长，不代表价格或性能差异；已指定计费方式时直接按[付费方式与购买时长](knowledge://clouds/aliyun/products/selectdb/configure-instance.md)核对条件必填、参数绑定、条件创建与输出。常规新建无冲突或其他需求时，到此即可。
- **规格、版本与网络**：`DBInstanceClass` 按核数与内存整档取官方固定捆绑规格，不可拆开自定义，且是创建时输入、不支持原地更新；档位映射、可售性、引擎版本、VPC/交换机/可用区关系与容量不足迁移路径见[规划并创建 SelectDB 实例](knowledge://clouds/aliyun/products/selectdb/create-instance.md)，仅在需要自选档位、核对可售性、规划网络或迁移时读取。
- **访问配置**：需要初始密码、白名单或连接地址输入时读[配置 SelectDB 访问与连接](knowledge://clouds/aliyun/products/selectdb/configure-access.md)。
- **变更既有实例**：已核实属性不支持原地栈更新，改配置走产品侧途径或新建实例加迁移，见[迁移 SelectDB 实例配置并保护既有实例](knowledge://clouds/aliyun/products/selectdb/migrate-configuration.md)。
- **故障排查**：创建、连接或引用报错，或需确认版本、预付费时长来源差异时，读[SelectDB 实例常见故障与配置排查](knowledge://clouds/aliyun/products/selectdb/troubleshooting.md)按症状分诊。
- **跨产品语法**：仅配置专题未覆盖的跨产品语法或参数元数据，才读[ROS 原生模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)与[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)，产品间导航见[阿里云产品知识导航](knowledge://clouds/aliyun/products/index.md)。
