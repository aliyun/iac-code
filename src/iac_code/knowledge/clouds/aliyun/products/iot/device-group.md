# 创建设备分组与命名验收（ALIYUN::IOT::DeviceGroup）

返回[物联网平台 IoT 入口](knowledge://clouds/aliyun/products/iot/iot.md)。字段与约束以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-devicegroup)为准；未覆盖字段按[核对资源定义与输出](knowledge://clouds/aliyun/products/iot/schema-validation.md)查证，不写入未验证值。

## 何时采用

`ALIYUN::IOT::DeviceGroup` 在物联网平台实例下**新建**设备分组，按业务维度组织设备，是创建资源而非只读查询；只读取已有分组改用只读查询资源或平台 API，复用已有分组时直接引用其 `GroupId`，不要为套用示例重复建组。它只创建分组本身，不注册设备、不创建产品，也不依赖 `ProductKey`：注册设备身份用 `ALIYUN::IOT::Device`（见[注册设备与身份管理](knowledge://clouds/aliyun/products/iot/device-registration.md)），对上报数据做筛选转发用 `ALIYUN::IOT::Rule`（见[数据流转规则与设备联动](knowledge://clouds/aliyun/products/iot/rule-forwarding.md)）。

**建组不等于入组**：本资源属性只有名称、描述、父组与实例，没有设备成员清单；创建分组不会自动把任何设备加入该组，成员归属是另行的管理操作（查[产品文档](https://help.aliyun.com/zh/iot/)），不要据建组成功推断设备已入组。

## 创建前命名验收

`GroupName` 是本资源唯一必填属性（String），且「允许更新」为否，名称必须在首次创建前定妥并通过验收。官方约束（[资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-devicegroup)）：

- **必填**：缺 `GroupName` 无法创建；设备 `DeviceName` 可选、不指定时随机生成，必填性不同。
- **长度 4～30 个字符，上下限都要判**：一个中文按 2 个字符计，折算长度 = 2×汉字数 + 其余字符数，须落在 4～30 闭区间。纯中文的合规区间是 2～15 个汉字（1 个汉字折 2 不足下限，16 个汉字折 32 超上限）；3 个字母或数字同样不足 4。含中文时先折算再判，不能只数字符个数。
- **允许字符**：中文、英文字母（大小写）、数字、下划线（_）；短划线（-）、点号（.）、空格、@、冒号（:）等符号不在允许集内。

**不要沿用设备命名规范**：设备 `DeviceName` 为 4～32 字符且允许短划线等符号（见[设备专题](knowledge://clouds/aliyun/products/iot/device-registration.md)），规则 `Name` 为 1～30 字节、允许短划线（见[规则专题](knowledge://clouds/aliyun/products/iot/rule-forwarding.md)），三者约束互不通用：设备名允许的特殊字符里只有下划线可共用，其余符号一律不合规。未经验收把设备名直接当分组名是常见错误：

- 32 字符的设备名：超出分组名 30 字符上限，不合规。
- 含短划线（-）的设备名：短划线不在分组允许字符内，不合规。

两类名称都应在创建前改用满足上述长度与字符集的名称，不能提交不合规名称并期待创建成功或平台自动改写。验收顺序：先按中文折算核长度区间，再逐字符核允许字符集，两项都通过才提交创建；两项互不替代，超长又含短划线的名称须同时改长度和字符。判据只有分组规则，与名称来源无关：本身已同时满足分组约束的名称可以沿用。名称由参数或上游输入传入时，`String` 参数类型本身不保证满足产品侧命名约束，须对实际取值逐项验收；结构校验不会替你纠正名称。

**改的是分组名，不是设备名**：不合规时修正分组名或其输入参数的取值，不要为迁就分组约束去改设备名——`ProductKey`＋`DeviceName` 是设备标识且注册后不可原地更新，改设备名会改变设备标识，并需重新核对设备端接入配置与规则数据源绑定（见[设备专题](knowledge://clouds/aliyun/products/iot/device-registration.md)）。常见改法：短划线换成允许集内的下划线（如 `dev-01` 改为 `dev_01`，折算 6 个字符，长度与字符集两项均通过），超长的按业务含义缩写到折算后 4～30 个字符；替换或缩短后重新折算长度并复核下限与字符集，两项都通过再提交。长度通过不代表字符通过：3 个汉字加 `A-1` 折算为 9 落在区间内，但短划线仍使该名称不合规。

**口径与不推断**：英文 schema 摘录只列 letters/digits/underscores，未提中文与计数口径，属不完整摘录，命名完整约束以中文官方资源文档为准，不据摘录推断完整校验白名单。官方只声明 `GroupId` 是系统生成的全局唯一标识，未给出分组名唯一性约束，不推断名称必须唯一或可重复；名称合规、模板可解析也不代表云端已创建成功。

## 属性接入与外部输入

- 官方属性表中 `GroupName`、`GroupDesc`、`SuperGroupId`、`IotInstanceId` 均为 String，外部输入按 String 接入；`GroupName` 由上游专用输入交付时直接引用该输入，不另设别名属性。
- 本资源属性只有上述四项，没有 `ProductKey`、`DeviceName`，设备侧输入不接入分组；实例输入能否与设备共用取决于是否同一实例，见下节。
- 属性名不等于参数名：承载 `GroupName`、`IotInstanceId` 的参数名沿用调用方已明确绑定的名称，不要按属性名改名；参数命名、类型与「必填、无默认值」的落地写法见[核对资源定义与输出](knowledge://clouds/aliyun/products/iot/schema-validation.md)与[参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。

## 依赖与生效条件

- **实例**：`IotInstanceId` 可选、创建后不可更新；公共实例不传入此参数，需指定实例时传入目标实例 ID（控制台概览页可查），不要一律省略或当作无条件必填。分组创建在该实例下，须与要组织的设备指向同一实例。
- **父组**：`SuperGroupId` 可选、不可更新；省略即创建一级分组，传入已存在父组 ID 创建其子分组。同栈先建父组再建子组时，子组 `SuperGroupId` 引用父组资源的 `GroupId` 输出（最短片段：`{"Fn::GetAtt": ["<父组逻辑ID>", "GroupId"]}`）即自动建立依赖，不硬编码运行期才确定的 ID。
- **可创建地域**：中国（上海）、新加坡、日本（东京）、德国（法兰克福）、美国（硅谷）、美国（弗吉尼亚）。属部署地域限制，不是资源属性，不写入 `Properties`；目标地域不在列表内时先核对官方当前列表，再决定调整地域或改用其他方案。
- **变更边界**：`GroupName`、`SuperGroupId`、`IotInstanceId`「允许更新」均为否，名称、父组与实例须首次创建前定妥，创建后改名、换父组、换实例不能原地生效；`GroupDesc` 可选、不超过 100 个字符（一个中文按 2 个字符计），是四个属性中唯一可原地更新的。改名与迁移的处置另查官方文档，本页只覆盖首次创建前的验收。

## 输出与引用

- `Fn::GetAtt` 合法输出：`GroupId`（系统为分组生成的全局唯一标识符）、`IotInstanceId`。读取分组 ID 用 `{"Fn::GetAtt": ["<分组逻辑ID>", "GroupId"]}`；`Ref` 指向资源本身，不等同于读取输出属性，也不要用输入的 `GroupName` 或参数替代资源返回值。`IotInstanceId` 既是输入属性也是返回属性：输入指定分组所在实例，输出读取资源返回的实例 ID，同名不表示可用输入参数替代返回值。
- 不要把 Device（`IotId` 等）或 Rule（`RuleId` 等）的输出套用到分组；创建与只读查询支持的返回属性不同，分别核对官方 schema。
- 分组受 `Condition` 控制时，依赖其输出的 Outputs 绑定同一 `Condition`，避免条件不成立时引用未创建资源；条件函数与操作数顺序按所用 ROS 模板约定核对。
- 必填齐备与名称合规只说明配置满足已知约束；结构校验不证明云端权限、部署结果或设备入组，通用查证顺序与校验边界见[核对资源定义与输出](knowledge://clouds/aliyun/products/iot/schema-validation.md)。
