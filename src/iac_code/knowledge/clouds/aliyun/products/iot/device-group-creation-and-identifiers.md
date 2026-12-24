# 设备分组创建与标识交付（ALIYUN::IOT::DeviceGroup）

何时用本页：在 ROS 栈内新建设备分组，需要判断地域、实例、父组依赖或更新语义，或要把系统生成的分组标识交给后续配置与栈输出时。选型结论见主入口[物联网平台 IoT 产品指南](knowledge://clouds/aliyun/products/iot/iot.md)。分组已存在、业务只需引用时不在栈内重复创建，改用调用方提供的分组 ID 并确认其属于目标实例。字段与输出依据[官方 DeviceGroup 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-devicegroup)。

## 用途、依赖与创建前置

- 能力边界：`ALIYUN::IOT::DeviceGroup` 用于创建分组，不是只读查询；官方属性只描述分组自身（名称、描述、父组、实例），不含设备成员字段。它不创建产品、不注册设备，也不创建数据转发规则；设备如何入组、哪些下游功能消费分组 ID，本资源官方正文未说明，按[物联网平台产品文档](https://help.aliyun.com/zh/iot/)核对，不从属性名推断入组动作或云端结果。
- 地域：官方列出支持创建分组的地域为上海、新加坡、日本（东京）、德国（法兰克福）、美国（硅谷）、美国（弗吉尼亚），部署前按官方页面核对最新支持地域。地域名称与 ID 对照见[官方地域和可用区文档](https://help.aliyun.com/zh/document_detail/40654.html)。地域不符时改选受支持地域，或栈内不再创建分组、改为引用调用方提供的既有分组标识；此时改名称、描述或实例 ID 都无效。
- 实例：`IotInstanceId` 可选，公共实例按官方定义不传入；非公共实例传目标物联网实例 ID，分组落在该实例下。调用方明确要求传入且与实例类型不冲突时，不因属性可选而省略。跨实例复用模板时先确认目标实例可用，不沿用原实例标识。
- 父组：`SuperGroupId` 是父组 ID，创建一级分组时不传入；建子组时父组标识来自既有分组 ID 或同栈父组资源的 `GroupId` 输出，不能填父组名称。
- 必填与更新：必填属性只有 `GroupName`，长度 4~30 个字符，可含中文、大写字母、小写字母、数字和下划线（`_`），一个中文占两个字符。`GroupDesc` 可选，长度不超过 100 个字符，一个中文占两个字符。官方标注允许更新的只有 `GroupDesc`；`GroupName`、`SuperGroupId`、`IotInstanceId` 不允许更新。改描述可走更新；改名、换父组或换实例前核对官方更新行为，不假设原地生效，也不据此推断替换或重建结果。

## 输出取值与引用条件

官方 `Fn::GetAtt` 输出为 `GroupId` 与 `IotInstanceId`（[返回值说明](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-devicegroup#reference-2317454)）。同栈新建分组后，向后续配置或栈输出交付分组标识时：

- 分组 ID 读取 `GroupId`，它是系统为分组生成的全局唯一标识符，创建前无法预知，只能在资源创建后读取：`{"Fn::GetAtt": ["<分组资源逻辑ID>", "GroupId"]}`。把该表达式放在后续配置或 `Outputs` 的取值位置，即建立对该分组资源的依赖。
- 实例标识按需读取同一资源的 `IotInstanceId` 输出，或复用调用方给出的实例 ID。分组 ID 定位分组，实例 ID 定位实例，不能互相替代；公共实例未传 `IotInstanceId` 时该输出取什么值官方未说明，需要确定时核对实际创建结果。
- `GroupName` 是名称输入，不能代替 `GroupId`；不凭名称、实例 ID 或前缀拼造、猜测 ID，也不硬编码未经创建结果确认的 ID。`Ref` 指向分组资源返回什么，官方分组文档未说明；需要分组 ID 时直接取 `Fn::GetAtt` 的 `GroupId`，不假设 `Ref` 等价。
- `Fn::GetAtt` 首个操作数必须是同栈实际声明的分组资源逻辑 ID，属性必须属于该创建资源的输出清单；不靠书写顺序建立依赖。
- 条件创建：分组资源带 `Condition` 时，读取 `GroupId` 的输出项或下游资源须带同一条件，或能蕴含分组已创建的条件；否则在未创建的分支上取 `Fn::GetAtt` 会失败。复用已有条件前先核对它的实际判断表达式。通用条件与输出结构见[ROS 模板通用实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。
- 同栈父子分组：子组 `SuperGroupId` 引用父组资源的 `GroupId` 输出即建立隐式依赖，父组先创建；两者条件创建时条件须一致或相互蕴含。同栈存在多个分组时，逐个资源读取各自的 `GroupId`，不要把一个分组的标识用于另一个分组或另一实例下的分组。
- 只读查询类 API 或数据源资源的返回字段与创建资源输出不是同一集合；出现类型或输出错误时按各自官方定义核对，不互相套用，也不跨资源套用 Device、Rule 的输入或输出清单。

## 输入误用与核对边界

- 官方分组输入属性只有 `GroupName`、`GroupDesc`、`SuperGroupId`、`IotInstanceId`，不含 `ProductKey`。`ProductKey` 是 `ALIYUN::IOT::Device` 的必填输入，不要因同属 IoT 产品或存在依赖链就移植到分组，也不凭 API/SDK 参数推断分组属性；报属性不存在或校验失败时先核对该资源自己的官方属性表。
- 出现输入参数错误时，先核对是否误用另一资源的输入：确认分组属性只按自身 schema 绑定，再逐项核对调用方明确给出的绑定。调用方以“另传/传入某属性”方式点名的名称（如 `IotInstanceId`）是分组属性名而非参数名，对应参数与其余未单独指定的参数按调用方命名规则定名，不沿用裸属性名作参数名，下游 `Ref` 同步指向最终参数名、不残留旧名称；启用/交付开关等控制参数不得误绑到分组属性。外部输入参数只为真实存在且本次需要设置的属性声明。四个输入属性均为 String；调用方直接交付单个字符串属性值时参数也用 String，不先包装成 Json 再取字段。其余参数命名与展示字段规则按[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
- 必填表达（通用参数规则，分组参数同样适用）：调用方要求“必填参数 / 无默认值”时不写 `Default`，以缺少默认值表达必填，不要为表达必填而添加 `Required`。官方 Parameters 语法中 `Required` 只在前端体现效果、不参与参数校验，是否必须传值由是否缺少 `Default` 决定；`Required`、`Description`、`Label` 等展示字段只在调用方逐字点名时写入（[官方 Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- 出现输出错误时，先确认读取的是分组创建资源公布的 `GroupId` / `IotInstanceId`，而不是 `GroupName` 输入、Device 输出或只读查询返回字段。
- 字段级确认顺序：本页已按官方正文核对的必填属性与 `Fn::GetAtt` 输出清单可直接作为配置依据，官方链接用于溯源；缺字段、版本差异或结论冲突时依次查[官方 DeviceGroup 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-devicegroup)或目标 schema、ROS `GetResourceType` 或资源目录摘要、对应 IoT 官方操作文档。参数命名与展示字段规则直接读[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。分组字段的补充核对限定在本产品目录（主入口与同目录专题）或官方资源定义：其他产品也有 `GroupName`、`GroupId`，含义与类型与本资源不同，跨产品同名或近似字段不能作为分组依据；已读页面给出的同一结论不再重复全库检索。
- 文档搜索或抓取出现 DNS 解析失败、元数据临时不可用属于环境临时故障，不说明属性或输出不受支持，也不推翻本页已核实的 `GroupId` / `IotInstanceId` 输出结论；已覆盖字段沿用本页结论并如实说明临时失败，只有未覆盖字段才换另一条官方路径核对，不对同一 URL 反复重试；不改用记忆中的 schema、名称拼造或另一资源字段替代核对。
- 摘录或样例只列部分取值时按常见示例处理并链接官方完整定义，不写成完整枚举或校验白名单。设备入组方式、分组标识在其他资源中的具体消费方式与云端生效结果，现有依据未覆盖；需要时查[官方物联网平台文档](https://help.aliyun.com/zh/iot/)的分组操作说明，不在模板里推断。

## 相关页面

- 主入口：[物联网平台 IoT 产品指南](knowledge://clouds/aliyun/products/iot/iot.md)
- 设备注册对照：[设备注册配置与排查](knowledge://clouds/aliyun/products/iot/device-registration-troubleshooting.md)
- 官方分组资源文档（含地域、属性与返回值）：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-devicegroup>
