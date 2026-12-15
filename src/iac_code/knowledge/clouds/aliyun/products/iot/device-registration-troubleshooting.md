# 设备注册配置与排查（ALIYUN::IOT::Device）

何时用本页：在 ROS 栈内新注册设备，需要地域 ID 对照、实例与 LoRaWAN 条件判断、命名与备注名生效条件、参数字段取舍、完整输出清单或分步排查动作时。选型结论与资源依赖见主入口[物联网平台 IoT 产品指南](knowledge://clouds/aliyun/products/iot/iot.md)；本页承接字段级配置和排查。仅引用既有设备、不在栈内注册时无需地域核对，但仍要确认设备标识来源有效。

## 地域与部署前置

注册仅支持六个地域：中国（上海）、新加坡、日本（东京）、德国（法兰克福）、美国（硅谷）、美国（弗吉尼亚）。六个地域按列出顺序对应 `cn-shanghai`、`ap-southeast-1`、`ap-northeast-1`、`eu-central-1`、`us-west-1`、`us-east-1`（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-device)；名称与 ID 的完整对应见[官方地域和可用区文档](https://help.aliyun.com/zh/document_detail/40654.html)）。该清单只约束设备注册操作，不代表平台其他功能的地域范围；跨地域复制或隔期复用模板时按官方文档最新内容重新核对。

栈的实际部署地域由创建栈时的控制台选择或 `CreateStack` 的 `RegionId` 决定，不在 Device 资源属性里。地域不符时二选一，不要原样部署：改选受支持地域，或栈内不再注册新设备、改为引用既有设备；此时先改命名、实例 ID 或密钥都无效。改选地域前确认目标产品与实例在新地域可用（控制台查看或 `QueryProductList`），不沿用原地域的产品标识；改引用既有设备时确认调用方提供的设备标识可用于目标业务链路。

## 字段约束与配置判断

- `ProductKey` 必填，指向当前账号下已存在的产品（控制台或 `QueryProductList` 核对）；Device 不创建产品。
- `IotInstanceId`：公共实例不指定；非公共实例传实例 ID，设备须与所属产品同实例，同栈设备与规则保持同一实例。
- 创建 LoRaWAN 设备时 `DevEui` 与 `PinCode` 必须同时提供，普通设备不写入这两个条件属性。
- 输入属性全部为 String，`DevEui` 形似数字也不是整数类型；调用方用专用参数直接交付 Device 的单个 String 属性值时，该参数同样用 String，资源属性直接引用该参数，不先包装成 Json（绑定细节见下文“校验报输入、类型或输出错误时”一节）。
- `Fn::GetAtt` 常用 `IotId`（设备唯一标识）、`DeviceName`、`ProductKey`；输出名 `NickName` 与输入属性 `Nickname` 大小写不同；`DeviceSecret` 为敏感设备密钥，除非明确要求不要暴露到 `Outputs`。

## 命名与备注名生效条件

以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-device#reference-2317454)为准，两个名称字段的省略结果不同：

- `DeviceName` 可选，省略时系统随机生成；指定时长度 4–32 个字符，可包含英文字母、数字和特殊字符 `-`、`.`、`_`、`@`、`:`。需要确定名称时显式提供，或通过 `Fn::GetAtt` 读取实际返回的 `DeviceName`。
- `Nickname` 可选，指定时长度 4–64 个字符，可包含汉字、大写字母、小写字母、数字和下划线（`_`），一个汉字占 2 个字符；省略时系统不会为设备生成备注名。业务依赖备注名展示、检索或运维标注时，必须显式提供满足约束的取值；不要因 `DeviceName` 可随机生成而推断 `Nickname` 也会自动生成，也不要用设备名、产品名或其他展示字段替代备注名。

### 省略还是显式提供备注名

- **显式提供**：控制台人工识别、记录设备用途或下游需要备注名，或调用方明确要求传入 `Nickname` 时，传入合规取值并按其绑定与命名规则接入；不要因 schema 可选而省略。
- **省略**：不需要备注名时直接省略，不要因误以为系统会自动补值而省略，也不要在模板中假设存在备注名。
- **输出核对**：输入属性名为 `Nickname`，`Fn::GetAtt` 输出名为 `NickName`。省略输入后该输出取什么值，官方资源文档未说明；需要确定时核对实际创建结果或[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-device#reference-2317454)，不推断空值语义。

## 注册失败排查顺序

按顺序排查：地域 → 产品标识（`ProductKey`）→ 实例条件（`IotInstanceId`）→ LoRaWAN 条件字段（`DevEui`/`PinCode`）→ 命名（`DeviceName`/`Nickname`）。各项均满足仍失败时，按错误码核对官方资源定义与 API 文档。

## 校验报输入、类型或输出错误时

- **绑定归属**：逐个资源核对调用方明确给出的参数名与引用目标是否逐字保留；以“另传/传入某属性”清单给出的名称是资源属性名而非参数名，对应参数与其余未指定参数按调用方命名规则定名，不沿用裸属性名；下游 `Ref`/`Fn::GetAtt` 同步指向最终参数名，不残留旧名称。每个属性只绑定为其供值的参数或资源输出，启用开关等控制参数与 Rule 的输入不得误绑到 Device 属性。排除误绑后再怀疑资源 schema。
- **参数类型**：调用方用专用参数直接交付 Device 的单个属性值时，参数声明为 String，属性直接引用该参数；不要把直接交付的字符串值包装成 Json 后再取字段。其余参数的命名与展示字段规则按[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
- **输出取值**：`Fn::GetAtt` 只能取该创建资源输出清单内的属性，Device 完整清单为 `DeviceName`、`DeviceSecret`、`IotId`、`IotInstanceId`、`IpAddress`、`NickName`、`NodeType`、`ProductKey`、`ProductName`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-device#reference-2317454)）。只读查询类 API 或数据源资源的返回字段与创建资源的输出不是同一集合，出现类型或输出错误时按各自官方定义核对，不互相套用。
- **必填与展示字段**：调用方说“必填参数 / 无默认值”时，校验含义是不写 `Default`，不是要求写 `Required`。ROS 参数是否真正必填由是否缺少 `Default` 决定；`Required`、`Description`、`Label` 与模板级描述、元数据仅为前端展示或前端效果，不参与校验（[官方 Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。除调用方逐字点名外，不要为了表达必填而添加这些字段。
- **条件创建一致性**：输出条件须与资源条件相同或能蕴含资源已创建，否则该分支对未创建资源取 `Fn::GetAtt` 会失败；复用已有条件先核对实际判断表达式。通用模板结构见[ROS 模板通用实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 相关页面

- 主入口：[物联网平台 IoT 产品指南](knowledge://clouds/aliyun/products/iot/iot.md)
- 官方设备资源文档（含支持地域与字段约束）：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-device>
