# 云数据库Memcache版

云数据库Memcache版（ApsaraDB for Memcache）是基于内存的缓存服务，支持 Key-Value 数据结构与海量小数据的高速访问，兼容 Memcached 协议的客户端均可直接通信，用于缓解后端存储压力、提升网站与应用的响应速度（[产品文档](https://help.aliyun.com/zh/memcache/)）。在 ROS 中本产品覆盖两类资源：`ALIYUN::Memcache::Instance` 创建实例，`ALIYUN::Memcache::Whitelist` 为实例配置 IP 访问白名单。本页只给选型结论与索引，具体配置判断、联动约束与排查步骤在同目录专题中按需读取。

## 导航

- ROS 模板最佳实践：[ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)
- 模板参数规范（`AssociationProperty`、`Label`、分组等）：[template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)
- 产品知识总导航：[产品导航](knowledge://clouds/aliyun/products/index.md)
- 实例与白名单创建配置要点：[instance-whitelist-setup.md](knowledge://clouds/aliyun/products/memcache/instance-whitelist-setup.md)
- 实例创建前计费与续费参数自检：[instance-billing-check.md](knowledge://clouds/aliyun/products/memcache/instance-billing-check.md)

## 核心选型

- **新建还是复用实例**：栈负责新建缓存实例时声明 `ALIYUN::Memcache::Instance`；实例已存在、只需配置访问控制时仅声明 `ALIYUN::Memcache::Whitelist`，其必填 `InstanceId` 用 `Ref` 引用调用方提供的实例 ID 参数，不要为了引用而重复创建实例。
- **计费与续费必须在创建前定妥**：`ChargeType`、`Period`、`AutoRenew`、`AutoRenewPeriod` 存在条件必填联动，且官方标注均不允许更新；照搬示例改计费方式或开启自动续费后，先按[实例创建前计费与续费参数自检](knowledge://clouds/aliyun/products/memcache/instance-billing-check.md)核对三类常见误配再提交。
- **必填性与规格**：`ALIYUN::Memcache::Instance` 没有无条件必填属性，官方属性表与 Schema 摘要中已列属性均标注可选，必填约束只以条件联动出现；其中 `Capacity`（integer，单位 MB）与 `InstanceClass`（实例规格）至少提供其一。判断依据与配置边界见[实例与白名单创建配置要点](knowledge://clouds/aliyun/products/memcache/instance-whitelist-setup.md)。
- **网络类型**：`NetworkType` 默认 `CLASSIC`（经典网络）；业务在专有网络中时必须显式取 `VPC`。网络配套属性与易错边界见[实例与白名单创建配置要点](knowledge://clouds/aliyun/products/memcache/instance-whitelist-setup.md)。

## 资源与输出属性

| 资源类型 | 用途 | 可用输出属性（`Fn::GetAtt` 合法目标） |
| --- | --- | --- |
| `ALIYUN::Memcache::Instance` | 创建云数据库Memcache版实例 | `ConnectionDomain`、`InstanceId`、`InstanceName`、`Port`、`QPS` |
| `ALIYUN::Memcache::Whitelist` | 为指定实例配置 IP 访问白名单分组 | `SecurityIpGroupAttribute`、`SecurityIpGroupName`、`SecurityIps` |

仅可使用上表列出的输出属性，不得凭 API 返回字段推断未列出的属性；白名单资源没有 `InstanceId` 输出，取实例 ID 应引用实例资源或调用方参数。

## 资源依赖

- [`ALIYUN::Memcache::Instance`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-memcache-instance#concept-2487539)：VPC 网络下依赖调用方的既有网络资源，`VpcId`、`VSwitchId` 引用其标识；`ZoneId` 指定主可用区，可用 `DescribeZones` 查询可用区。
- [`ALIYUN::Memcache::Whitelist`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-memcache-whitelist#concept-2473472)：依赖目标实例，`Properties.InstanceId`（string，必填）指向实例 ID（全局唯一）；同栈创建实例时引用实例资源，ROS 依据引用自动先创建实例、再创建白名单，复用已有实例时改引用调用方提供的实例 ID 参数。引用写法、分组命名规则与最短局部示例见[实例与白名单创建配置要点](knowledge://clouds/aliyun/products/memcache/instance-whitelist-setup.md)。

## 字段核对入口与边界

- 核对顺序：本页与专题已核实的属性类型、必填性、联动约束与输出属性可直接采用，不必为已覆盖的事实再发起远程查询；只有未覆盖、被截断或疑似版本差异的字段，才查官方资源文档或目标环境 Schema。
- 查询工具以会话实际暴露的为准，调用前先读该工具实际暴露的入参 schema：提供执行工具 `aliyun_api` 时用其查询目标资源定义（product 为 `ros`，action 为 `GetResourceType`，params 指定 `ResourceType`，如 `ALIYUN::Memcache::Instance`），不要假设它一定可用。若只暴露 API 元数据查询工具 `aliyun_api_doc`，它只按 product/action（及工具暴露的 version、detail 等选项）查询 OpenAPI 自身的元数据，不执行 API，也不接受 `params`/`ResourceType` 这类业务参数——把资源类型塞进元数据工具会直接报输入无效；此时具体资源类型的属性以本页与专题已核实的事实和官方资源文档为准，元数据工具仅在需要确认 API 自身调用签名时使用。「input is invalid」属入参错误，应先对照工具 schema 修正入参，不适用瞬时故障的原样重试。文档检索用 `aliyun_doc_search`（ROS 类目 `category_id=28850`）。不得凭记忆、字段名或 API/SDK 参数推断 ROS 层级与取值；无法确认时明确说明，不写入未核实的值。
- 元数据或文档服务出现 DNS 解析失败、「temporarily unavailable」等瞬时故障时，同一调用稍候至多重试一次；仍失败即按环境暂不可用处理：本页与专题已核实的结论（含必填性、条件联动与输出属性）直接采用并完成交付，断网不构成重新核验已覆盖事实的理由；仅对未覆盖项标注未核实与查询入口。不循环重试，不据此断言 API 不受支持或文档不存在。运行环境内部的源码、校验数据、资源索引与缓存文件既不是官方定义，也不能当作补充核验来源，不得以「准确性优先」为由翻找它们替代或佐证官方结论。
- 修改既有模板时，本产品约束只适用于本次涉及的资源，不据此删除既有非目标资源；某个场景的选择不能推广为产品的全局限制。
- 模板生成与离线校验通过不代表部署成功，本页不宣称库存、权限、部署或云端执行结果已验证。
