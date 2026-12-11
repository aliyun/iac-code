# 创建 EAIS 实例

## 何时采用

需要由当前 ROS 堆栈创建并管理 EAIS 实例，或在同一堆栈内先创建实例再把 `InstanceId` 提供给数据源或其他资源时，声明 `ALIYUN::EAIS::Instance`。实例已存在且只需读取属性时，改用[查询 EAIS 实例](knowledge://clouds/aliyun/products/eais/query-instance.md)，不要重复创建。

## 创建前提

`ALIYUN::EAIS::Instance` 的以下属性均位于资源 `Properties` 下，缺少任一项即不满足 [ALIYUN::EAIS::Instance Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eais-instance)：

- `CreateWithNotebook`：Boolean，决定创建路径。`true` 调用 `CreateEaiJupyter` 创建带 Notebook 的实例，`false` 调用 `CreateEai` 走普通创建路径。经参数提供时，参数类型也使用 Boolean；不能为规避布尔输入而省略该属性或写成字符串。
- `InstanceType`：EAIS 规格。可取值未在已核实摘要中枚举，部署前按官方 Schema 或产品文档确认目标地域可用规格，不要硬编码历史示例。
- `SecurityGroupId`：安全组 ID，不是名称。
- `VSwitchId`：交换机 ID，不是名称。

网络 ID 与目标 EAIS 的地域、可用区及账号权限必须匹配。EAIS 资源本身不默认创建安全组或交换机。

## 复用已有网络还是同栈创建

- **复用已有网络**：由调用方提供安全组与交换机 ID，模板保留引用。适合网络由统一平台管理、当前堆栈不应改变既有网络拓扑的场景。
- **同栈创建网络**：仅当本次部署确实需要新网络时，引用同模板已声明的安全组、交换机等网络资源输出；引用本身表达依赖，不要仅为满足 EAIS 必填项而擅自创建网络。
- 现有网络与 EAIS 区域不匹配时，先调整网络选择或确认可用性，不要在模板中静默改写既有网络资源。

## 按需配置

- `InstanceName`：仅在需要明确命名、控制台排查或输出实例名称时写入。
- `ResourceGroupId`：需要按业务线、环境或运维归属隔离资源时写入，取值为目标资源组 ID；实际授权与账单影响还取决于账号资源组策略。
- `EnvironmentVar`：用于实例初始化时设置环境变量。它是 List，完整路径为 `ALIYUN::EAIS::Instance.Properties.EnvironmentVar`；列表项结构未在摘要中覆盖，写入前查官方 Schema，不得凭字段名推断子字段。
- `PaymentType`：仅在需要显式声明付费类型时写入。已核实允许值为 `PayAsYouGo`；未写该属性时的服务默认值不在摘要内，需要时查官方 Schema。

可选属性按业务需求启用，不要为了“补全”模板而主动添加默认值。

## 与 ECS 协同

EAIS 产品能力上可将 GPU 等加速资源附加到 ECS 客户端实例；绑定输入与 `Client*` 输出的边界见[EAIS 产品能力与选型](knowledge://clouds/aliyun/products/eais/product-capabilities.md)。

## 容易踩的坑

- `CreateWithNotebook` 必填且必须为 Boolean，不能省略、写成字符串，或把 Boolean 参数引用写成普通字符串。
- `InstanceType` 取值未核实前，不要凭记忆补写。
- `EnvironmentVar` 是列表，不是键值对象；列表项结构未核实前不要写入具体子字段。
- `PaymentType` 当前只允许 `PayAsYouGo`，不要凭其他云产品经验扩展计费枚举。
- 不要把 `CreateEai` / `CreateEaiJupyter` 的 API 参数直接当作 ROS 属性；输出属性与 `Fn::GetAtt` 边界见[查询 EAIS 实例](knowledge://clouds/aliyun/products/eais/query-instance.md)。

## 官方资料

- `ALIYUN::EAIS::Instance` Schema：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-eais-instance>
- 产品概述：<https://help.aliyun.com/zh/eais/product-overview/what-is-eais>
