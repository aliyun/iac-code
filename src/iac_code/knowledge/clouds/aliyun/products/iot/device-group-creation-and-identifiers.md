# 设备分组创建与标识交付（ALIYUN::IOT::DeviceGroup）

复用已有分组时核对分组 ID 与目标实例，避免重复创建。新建分组的输入与输出见[官方 DeviceGroup 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-devicegroup)。

## 用途、依赖与创建前置

- 分组资源只管理名称、描述、父组和实例，不含成员字段。设备入组和分组 ID 的使用方式见[物联网平台产品文档](https://help.aliyun.com/zh/iot/)。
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
- 按调用方指定的参数名和绑定逐项核对 `Ref`。仅指定属性名时按命名规则生成参数名，控制开关单独处理。四个属性均为 String，直接传值时用 String 参数，详见[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
- 必填参数省略 `Default`。`Required` 仅用于前端展示，与 `Description`、`Label` 一样只按调用方明确要求填写（[官方 Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- 出现输出错误时，先确认读取的是分组创建资源公布的 `GroupId` / `IotInstanceId`，而不是 `GroupName` 输入、Device 输出或只读查询返回字段。
- 缺字段、版本差异或结论冲突时查[官方 DeviceGroup 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-devicegroup)、ROS `GetResourceType` 或资源目录，再查 IoT 操作文档。其他产品的同名字段不能作为依据。
- DNS 或元数据服务故障时沿用已确认字段，说明查询失败，未确认项改查其他官方来源。
- 样例仅列部分取值时，完整枚举以官方定义为准。设备入组与实际生效情况见[官方物联网平台文档](https://help.aliyun.com/zh/iot/)。

## 相关页面

- 产品与设备依赖见[物联网平台 IoT 产品指南](knowledge://clouds/aliyun/products/iot/iot.md)。
- 设备注册对照：[设备注册配置与排查](knowledge://clouds/aliyun/products/iot/device-registration-troubleshooting.md)
- 官方分组资源文档（含地域、属性与返回值）：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-devicegroup>
