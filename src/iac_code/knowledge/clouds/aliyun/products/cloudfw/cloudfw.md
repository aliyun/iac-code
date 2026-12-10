# 云防火墙（Cloud Firewall）

阿里云云防火墙是 SaaS 化防火墙，用于互联网边界、VPC 边界等云上流量的统一隔离管控，并提供访问控制、入侵防御、日志审计和多账号管理能力；NAT 边界防火墙用于防护私网 IP 访问互联网的流量。先按资产范围、流量、组网、功能和成本选择版本与容量，再安排实例、开关和策略。产品能力见[产品概述](https://help.aliyun.com/zh/cloud-firewall/product-overview/)与[版本功能对比](https://help.aliyun.com/zh/cloud-firewall/cloudfirewall/functions-and-features)。

下述 ROS 资源不能代替 VPC、NAT 网关等网络资产的创建，也不会自动配置访问控制策略。

## 按业务操作选择资源

### 创建实例：`ALIYUN::CLOUDFW::Instance`

用于购买并创建云防火墙实例，`PayType` 必填。先确定计费方式和 `Spec`，再按公网、VPC、NAT、访问控制、日志及多账号需求配置容量；订购周期、版本和部分容量存在联动，不能只按规格名称判断能力。

同栈资源需要实例 ID 时，用 `Fn::GetAtt` 读取该资源的 `InstanceId`。已有实例只需开启防护时，直接向开关资源提供真实实例 ID，不要为取得 ID 再创建实例；`IgnoreExisting` 也不是通用只读导入机制。计费、容量、复用和更新边界见[创建实例并开启防护](knowledge://clouds/aliyun/products/cloudfw/create-instance-and-enable-protection.md)，完整字段与输出以 [ROS Instance 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudfw-instance)为准。

### 开启全部开关：`ALIYUN::CLOUDFW::AllFwSwitch`

用于对指定实例执行一键开启所有防火墙开关，不创建实例，也不配置访问控制策略。`InstanceId` 在 schema 中是可选 String，但创建后不可更新；目标明确时应显式提供，不要推测省略后的选择行为。

- **同栈新建实例**：用 `Fn::GetAtt` 引用 `ALIYUN::CLOUDFW::Instance` 的 `InstanceId`，形成先创建实例、后开启开关的依赖。
- **复用已有实例**：提供真实字面 ID，或用 `Ref` 读取已声明的 String 参数；这不会建立栈内创建依赖。

官方未提供该资源的 `Fn::GetAtt` 返回属性，不要虚构开关状态或实例 ID 输出。条件部署、目标变更和结果核验见[创建实例并开启防护](knowledge://clouds/aliyun/products/cloudfw/create-instance-and-enable-protection.md)及 [ROS AllFwSwitch 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudfw-allfwswitch)。

### 查询地址簿：`DATASOURCE::CLOUDFW::AddressBook`

用于按必填的 `GroupUuid` 只读查询一个已存在的访问控制策略地址簿，不创建或修改地址簿，也不建立策略引用。UUID 可来自真实字面值、已声明参数的 `Ref`，或其他已声明资源的合法输出；目标必须存在且调用方有查询权限。

该数据源可独立于实例声明：`Instance` 不输出 `GroupUuid`，`AddressBook` 也不输出 `InstanceId`，不要为了“配套”虚构引用。`RefreshOptions` 控制堆栈更新时是否刷新查询；输出选择、数据新鲜度和地址簿生命周期见[查询并复用地址簿](knowledge://clouds/aliyun/products/cloudfw/query-address-book.md)及 [ROS AddressBook 数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-cloudfw-addressbook)。

## 操作决策与易错边界

- **读取不等于写入**：地址簿数据源输出可供 Outputs 或已核实的下游配置使用，但不能替代地址簿创建、地址修改或策略资源；需要写入时另查对应 ROS 类型及 schema。
- **条件必须一致**：条件创建实例、开关或数据源时，引用这些资源的下游资源和 Outputs 应与被引用对象处于一致的存在性分支，避免引用未创建的对象。
- **区分参数与资源约束**：文档默认值不构成自动补写可选属性的理由。参数级 `AllowedValues` 可按任务需要收窄输入，不是资源属性的完整枚举；`AssociationProperty` 等参数元数据也不能写入资源 `Properties`。
- **核对版本与验证结果**：取值、范围、条件必填关系或更新行为不明确时，查目标环境的 ROS `GetResourceType` 和当前官方定义；临时查询失败不能推断资源不受支持。本地解析或模板校验不证明库存、权限、实例状态、开关效果、地址簿内容或策略已生效，仍需独立模板校验和云端核验。

ROS 条件和函数见 [ROS 模板指南](knowledge://clouds/aliyun/products/ros/ros-template.md)，参数元数据见 [ROS 参数指南](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
