# 云数据库 SelectDB 版

云数据库 SelectDB 版是实时数据仓库 SelectDB 在阿里云上的全托管服务，用于海量数据分析；产品能力与控制台操作见[产品指南](https://help.aliyun.com/zh/selectdb/)。

需要由 ROS 新建并管理单个实例时使用 `ALIYUN::SELECTDB::DBInstance`（约束出处：[ROS 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-selectdb-dbinstance)）：它创建实例而非只读查询，依赖 VPC、交换机与可用区。已确定由栈新建后，查阅顺序固定为：

1. 先定 `ChargeType` 的付费方式；调用方已限定取值时，直接按该取值进入对应分支，不再另查付费资料。
2. 直达[配置 SelectDB 实例约束与生效条件](knowledge://clouds/aliyun/products/selectdb/configure-instance.md#付费方式与购买时长)；两分支的字段填/省略、条件必填与年/月组合只在该专题维护，常规字段、参数接入、条件创建与输出引用也在该页一次读完。
3. 无报错、无取值冲突，且无需选择具体规格、网络或可选访问属性时，读完配置专题即停止知识查询；不读创建规划、访问、迁移、排查、通用 ROS 页或在线资源定义。

## 核心选型与专题路由

- **复用还是新建**：仅连接或管理既有实例，或既有实例已够用（如短期分析验证）时复用不新建；需要由栈新建或配置实例时才声明该资源。
- **付费方式**：不能承诺固定购买时长选按量付费 `Postpaid`，能承诺固定购买时长选包年包月 `Prepaid`。判据只代表能否承诺固定时长，不代表价格或性能差异；分支字段的填/省略只在配置专题处理。
- **规格、版本与网络**：`DBInstanceClass` 按核数与内存整档取官方固定捆绑规格，不可拆开自定义，且是创建时输入、不支持原地更新；档位映射、可售性、引擎版本、VPC/交换机/可用区关系与容量不足迁移路径见[规划并创建 SelectDB 实例](knowledge://clouds/aliyun/products/selectdb/create-instance.md)，仅在需要自选档位、核对可售性、规划网络或迁移时读取。
- **访问配置**：需要初始密码、白名单或连接地址输入时读[配置 SelectDB 访问与连接](knowledge://clouds/aliyun/products/selectdb/configure-access.md)。
- **变更既有实例**：已核实属性不支持原地栈更新，改配置走产品侧途径或新建实例加迁移，见[迁移 SelectDB 实例配置并保护既有实例](knowledge://clouds/aliyun/products/selectdb/migrate-configuration.md)。
- **故障排查**：创建、连接或引用报错，或需确认版本、预付费时长来源差异时，读[SelectDB 实例常见故障与配置排查](knowledge://clouds/aliyun/products/selectdb/troubleshooting.md)按症状分诊；无报错且取值已定不读，不改既有实例不读迁移专题。
- **跨产品语法**：仅配置专题未覆盖的跨产品语法或参数元数据，才读[ROS 原生模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)与[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)，产品间导航见[阿里云产品知识导航](knowledge://clouds/aliyun/products/index.md)。
