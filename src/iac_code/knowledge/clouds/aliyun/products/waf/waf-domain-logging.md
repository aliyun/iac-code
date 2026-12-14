# 按域名开启 WAF 日志采集

返回 [Web应用防火墙（WAF）产品入口](knowledge://clouds/aliyun/products/waf/waf.md)。

本页适用于使用 `ALIYUN::WAF::LogServiceEnable`，为已添加到 WAF 的指定域名开启日志采集，以支持审计与攻击排查。资源用途、属性、更新约束和输出依据[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-waf-logserviceenable)。

## 采用条件与资源依赖

- 该资源由栈执行“开启指定域名日志采集”的配置动作，不是只读查询，也不负责购买实例或接入域名。只查询实例或域名信息时，不要为了读取数据而声明它。
- 已购 WAF 实例、目标域名已添加到该实例是前置条件。`InstanceId`（String，必填）可用 `DescribeInstanceInfo` 查询核实；该 API 只确认输入，不能替代 ROS 的开启动作。`Domain`（String，必填）必须填该实例侧已添加的域名名称，取得实例 ID 或通过参数校验都不会自动满足此前提。
- 复用已有实例时可由参数传入实例 ID；同栈新建实例时，可从实例资源实际支持的 `InstanceId` 输出用 `Fn::GetAtt` 引用，并建立所需创建依赖。不要填实例名称或资源逻辑 ID。若同栈还负责域名接入，必须先保证域名接入完成，再执行本资源；仅声明顺序或引用实例 ID，不能证明域名已添加。
- 两项属性的“允许更新”均为**否**。更新既有模板时仍需保留两项必填属性；需要更换实例或域名时，不要假定能原地修改，先按官方资源文档或 ROS `GetResourceType` 核对栈变更与替换影响。

新建实例的选型见[WAF 3.0 实例购买与计费选择](knowledge://clouds/aliyun/products/waf/waf-instance-purchase.md)，存量旧版实例维护见[旧版 WAF 实例模板维护](knowledge://clouds/aliyun/products/waf/waf-legacy-instance.md)。

## 与实例级日志配置的区别

`ALIYUN::WAF3::Instance` 的 `LogService` 是实例级日志服务开关，`LogStorage` 是日志存储容量；二者不能证明某个域名的采集已开启，也不能替代本资源。容量选择见[WAF 3.0 防护模块与容量扩展](knowledge://clouds/aliyun/products/waf/waf-protection-capacity.md)。本资源与旧版 `ALIYUN::WAF::Instance` 也是不同资源类型，命名空间相同不代表属性通用，不要复制旧版实例的 `WafLog`、`LogStorage` 等输入。

## 参数绑定与声明

先区分资源类型、资源逻辑 ID、属性名和参数名。`Type` 固定为 `ALIYUN::WAF::LogServiceEnable`；逻辑 ID 沿用调用方指定值，资源类型短名不会自动成为逻辑 ID。`Properties` 下始终使用官方属性名 `InstanceId`、`Domain`，不能改成调用方参数名；输出则引用资源逻辑 ID。

两项均为外部输入时，逐项按以下顺序处理：

1. **显式绑定优先**：以调用方给出的“哪个参数给哪个属性供值”为准，参数名不必与属性名相同。对应属性必须 `Ref` 该参数，名称逐字一致；不得改用默认名称，也不得为同一属性再生成默认参数。不要只寻找恰好名为 `InstanceId` 或 `Domain` 的参数，更不能借用另一资源或其他属性的输入。
2. **默认命名只处理其余输入**：未获显式绑定的外部输入，才按调用方约定以 `<实际资源逻辑ID><属性原名>` 作为默认参数名。例如只有 `Domain` 已显式绑定时，其余 `InstanceId` 才使用 `<实际资源逻辑ID>InstanceId`，不再生成 `<实际资源逻辑ID>Domain`。前缀取资源声明中的实际逻辑 ID，不取资源类型短名。这里的默认命名是模板接口约定，不是 WAF 属性默认值。
3. **类型由目标属性决定**：本资源两项属性均为 String，专用外部参数也声明为 String 并直接 `Ref`。不要自行假定参数内含同名键而改成 Json 拆值；只有调用方明确说明输入为对象或列表时，才采用相应类型与访问方式，且仍须保证属性得到 String。
4. **无默认值不等于添加 `Required`**：“属性必填”约束的是 `Properties`；“外部输入必填”要求调用方传值。调用方要求无默认值时，参数声明中省略 `Default`；ROS 在未传值且未定义 `Default` 时会报错。`Required` 只影响前端是否显示必填，不参与参数验证，不能代替无 `Default` 的传值约束，依据[ROS Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)。
5. **按调用方限定字段声明**：若调用方要求“仅使用指定字段”，普通无默认值 String 输入的最短声明为 `{"Type":"String"}`；仅在明确要求时添加 `AllowedValues`、`NoEcho` 等字段。“必填字符串参数”不是额外写入 `Required: true` 的授权；只有明确要求使用该声明字段时才添加。不要自行补充 `Description`、`Default` 或其他元数据。若调用方另有 Json 参数开启 `NoEcho` 等明确要求，则只对适用参数执行，不能为凑字段把 String 改成 Json。
6. **声明与消费者一一对应**：每个参数都应有实际消费者。逐项回读 `Properties.InstanceId`、`Properties.Domain` 的来源，排除重复、未使用、交叉绑定或误借其他资源的输入；下游需要同一值时沿用绑定后的来源。

多资源模板要逐个资源核对“属性 ← 显式参数、默认参数或其他资源输出”的映射；跨资源引用实例 ID 不会自动满足 `Domain` 已添加的前提。

## 生效条件与输出边界

官方资源定义对本资源的 `Fn::GetAtt` 仅列出 `InstanceId` 与 `Domain`。需要实例 ID 时使用：

```json
{"Fn::GetAtt": ["<日志采集资源逻辑ID>", "InstanceId"]}
```

需要域名时同理使用 `Domain`。占位符必须替换为资源声明的实际逻辑 ID；第一个元素逐字等于 `Resources` 下该资源的键名，第二个元素只使用官方列出的返回属性。按调用方要求的返回含义选择属性，不能用资源自身 `Ref`、直接回显输入参数或另一资源的返回属性代替本资源输出。即使实例 ID 最初来自实例资源，要求读取日志采集资源的实际返回值时，`Fn::GetAtt` 仍须指向本资源。创建/配置资源与只读 DataSource 的返回属性分别按各自 schema 核对，不互相移植。

不要虚构 `LogService`、`LogStorage`、日志库、日志项目或采集状态等输出。`InstanceId` 与 `Domain` 只标识操作目标，不表示采集状态或日志已经写入。资源受条件控制时，依赖该资源的 Output 也应使用同一条件，避免在未创建资源的分支中保留无效引用；条件未满足时，不能认定域名采集已经开启。

## 复核与成本边界

交付前依次回读：

1. `Type`、实际逻辑 ID，以及实例已购、域名已添加到该实例的前提。
2. 全部显式绑定，再检查其余输入的默认命名；逐项核对两个属性的 `Ref` 目标、String 类型、无 `Default` 语义及字段白名单，确认每项一个来源，无重复默认参数或误用其他资源的输入。
3. Output 的 `Fn::GetAtt`：逻辑 ID 与资源声明一致；返回实例 ID 时属性为 `InstanceId`，返回域名时为 `Domain`。不得改成 `Ref`、参数回显或该资源未声明的输出属性。随后核对资源与 Output 的条件一致性。

功能、条件和引用均正确后再评估容量与费用；成本估算不能替代这些检查。官方资源正文未列出本资源的独立计费属性，不应据此推断免费或无新增费用，实例级日志服务与存储容量按其实际计费规则另行核对。

完整属性定义与可运行示例见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-waf-logserviceenable)；未覆盖字段可用 ROS `GetResourceType`（`ResourceType` 传完整类型名）核对。WAF OpenAPI 动作元数据不能替代 ROS schema 来推断 `Properties` 或 `Fn::GetAtt`；查询工具暂时不可用也不等于资源不受支持，仍无法确认时明示未知，不猜测。
