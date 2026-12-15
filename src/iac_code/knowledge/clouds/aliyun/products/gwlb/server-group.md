# 创建 GWLB 服务器组并接入后端

本页处理 `ALIYUN::GWLB::ServerGroup` 的采用时机、依赖、配置取舍、引用与易错边界；字段级完整定义见 [`ALIYUN::GWLB::ServerGroup` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-gwlb-servergroup)。

## 何时采用

- GWLB 的后端不是直接挂在监听器上，而是先由服务器组承接 NVA 或其他需要接收三层流量的服务器集合；监听器随后通过 `ServerGroupId` 绑定该服务器组。
- 服务器组与业务栈同生命周期、需要统一创建和删除时，在本栈声明资源；由外部系统维护或多个栈共享时，不在本栈重复创建，改由监听器侧参数承接已有 ID，具体引用方式见 [绑定 GWLB 监听器并选择引用方式](knowledge://clouds/aliyun/products/gwlb/listener-binding.md)。
- 后端设备尚未确定时，可以先确定服务器组归属与调度、健康检查等能力，再补充成员；补充前必须核对 `Servers` 的完整列表项结构。

## 依赖与资源关系

- `VpcId` 必填，填写 VPC 实例 ID。它决定默认 `ServerGroupType=Instance` 时的合法后端范围：只能添加该 VPC 内的服务器；跨 VPC 场景先核对官方完整定义，不在模板中直接推断。
- `ResourceGroupId` 仅在需要把服务器组纳入指定资源组治理时填写。
- 本资源不创建 VPC，也不创建 GWLB 实例；监听器负责后续把实例与服务器组关联。

## 配置决策

- `Protocol` 是后端协议。已核对摘录可见取值为 `GENEVE`，默认值也是 `GENEVE`，完整定义以官方资源 schema 为准；没有锁定协议的明确需求时可依赖默认行为，需要模板显式表达该设计时再写入。
- `Scheduler` 影响流量分布。已核对摘录可见取值为 `5TCH`、`3TCH`、`2TCH`，默认 `5TCH` 为五元组一致性哈希，完整定义以官方资源 schema 为准；`3TCH`、`2TCH` 的完整释义未在摘录中给出，选择前查官方定义，不按名称猜测元组维度或适用场景。
- `ServerGroupType` 默认 `Instance`，已核对说明为可添加 Ecs、Eni、Eci 实例；另一可见值为 `Ip`，其完整适用条件未在摘录中给出，采用前核对官方定义。
- `HealthCheckConfig` 与 `ConnectionDrainConfig` 是 `Properties` 下的 map，`Servers` 与 `Tags` 是 list。子字段位于各自对象或列表项层级，不要平铺到 `Properties` 顶层；嵌套结构未在已核对资料中给出，启用前见 [核对 GWLB 字段与官方 schema](knowledge://clouds/aliyun/products/gwlb/field-verification.md)。
- `ServerGroupName` 长度为 2~128 字符，且须以大写字母或中文开头；完整允许字符集在摘录中截断，命名前查官方定义。`Tags` 最多 20 项，列表项结构以官方 schema 为准。

## 引用与输出

- `Fn::GetAtt` 可用输出包括 `ConnectionDrainConfig`、`CreateTime`、`HealthCheckConfig`、`Protocol`、`ResourceGroupId`、`Scheduler`、`ServerGroupId`、`ServerGroupName`、`ServerGroupType`、`Servers`、`Tags`、`VpcId`。
- 向监听器或外部系统暴露资源 ID 时使用 `ServerGroupId`。`Ref` 直接引用 `ALIYUN::GWLB::ServerGroup` 资源的返回值未在已核对资料中确认，资源间引用优先使用已核实的 `Fn::GetAtt` 输出。
- 条件化创建服务器组时，引用它的监听器和输出应保持同一条件链；通用条件写法见 [ROS 模板专题](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 易错边界

- 缺少 `VpcId`，或在 `Instance` 类型下把 `VpcId` 所指 VPC 之外的服务器加入 `Servers`。
- 把 `ServerGroupId` 误当 GWLB 实例 ID、VPC ID 或后端实例 ID；复用已有资源前先核对 ID 类型。
- 把 `HealthCheckConfig`、`ConnectionDrainConfig` 的子字段或 `Servers`、`Tags` 的列表项字段平铺到 `Properties` 顶层。
- 把 Listener 的属性或输出套用到服务器组，或从其他负载均衡产品推断协议、调度算法和服务器类型。
- 在不理解影响时盲目补写默认值，或在需要锁定协议、调度、成员、健康检查或连接排空行为时遗漏关键配置。

## 官方来源

- [`ALIYUN::GWLB::ServerGroup` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-gwlb-servergroup)
