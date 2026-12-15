# 模板参数绑定与命名（Hologres 两类资源通用）

何时采用：为 `ALIYUN::Hologram::Instance` 或 `DATASOURCE::Hologram::Instance` 编写或复核 `Parameters` 段与属性绑定时。资源属性语义、必填项与取值联动见各自专题：[创建与变配 Hologres 实例](knowledge://clouds/aliyun/products/hologram/instance-provisioning.md)、[复用与查询已有 Hologres 实例](knowledge://clouds/aliyun/products/hologram/instance-reuse.md)。返回产品入口：[实时数仓 Hologres](knowledge://clouds/aliyun/products/hologram/hologram.md)。

## 类型映射与绑定

- 参数 `Type` 按属性类型映射，官方只支持 `String`、`Number`、`CommaDelimitedList`、`Json`、`Boolean`（[官方模板参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）：文本用 `String`（如查询资源的 `InstanceId`、创建资源的 `InstanceName`），整数（`Cpu`、`StorageSize`、`ColdStorageSize`、`Duration`、`GatewayCount`）用 `Number`，布尔（`AutoPay`）用 `Boolean`，列表（`Endpoints`、`Tags`）用 `Json`。不要自造类型名、把列表塞进字符串或把整数写成文本。
- 绑定按语义一一对应：每个属性引用承载其取值的参数，不要把启停等控制开关误绑为业务属性值（如创建资源的 `ProductCode`，见创建专题）。
- 输入不能跨资源套用：`InstanceId`、`RefreshOptions` 是查询资源的输入，创建资源没有 `InstanceId` 输入（它是创建资源的输出）。

## 必填与参数元数据

- “无默认值的必填参数”只由不写 `Default` 表达，与 `Required` 无关：官方称 `Required` 只影响控制台前端展示、不影响校验，未传值且无默认值时 ROS 始终按必填处理；保留 `Default` 再写 `Required: true` 不构成必填。需求未逐项指定参数元数据时，不给任何参数（含必填参数）写 `Required`；称参数“必填”不是补写 `Required: true` 的依据。
- `NoEcho` 等其余参数元数据同样只在需求逐项指定时写入，不主动补齐；字段定义查[官方模板参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)。
- `AllowedValues` 只承载需求逐项明确列出的取值集合；泛称“按指定取值限制用 AllowedValues”而未列出具体值，不构成此要求。schema 自带封闭枚举由 ROS 在资源属性层校验，需求未要求时不复制成参数白名单，也不追加其他元数据；开放示例（如创建资源 `Cpu` 常见档位，1024 核以上可经工单开通）写成封闭白名单会收窄可接受取值。

## 命名规则覆盖范围与复核顺序

- 命名规则覆盖所有未显式给出参数名的参数：调用方按属性名列出要传递的属性（含可选属性）是在指定属性而非参数名，对应参数同样按统一命名规则命名；仅显式写出的参数名例外，可选属性不得退回裸属性名。
- 复核顺序：先核对调用方明确指定的绑定与引用目标；再按命名规则逐个核对全部参数名、各属性 `Ref` 目标与参数类型；最后核对下游引用与是否误用另一资源的输入。下游取返回属性用 `Fn::GetAtt`，不用输入参数替代资源返回值；调用方明确指定引用表达式（如输出直接 `Ref` 资源逻辑 ID）时按其指定书写，不改写成另一种写法。

参数层字段不属于资源 schema；核实路径与校验边界见[核实 Hologres 资源字段与模板校验](knowledge://clouds/aliyun/products/hologram/schema-verification.md)。
