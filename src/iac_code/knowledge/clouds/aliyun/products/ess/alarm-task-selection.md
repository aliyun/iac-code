# 报警任务选型与适用条件（ALIYUN::ESS::AlarmTask）

回链：[弹性伸缩产品入口](knowledge://clouds/aliyun/products/ess/ess.md)。本页回答“用某个监控指标驱动伸缩组扩缩”时的选型决策：指标类型怎么选、统计方法与周期怎么同指标定义对齐、触发延迟怎么估算、哪些条件不适用。接线与字段核对见[接线与字段核对专题](knowledge://clouds/aliyun/products/ess/resource-wiring.md)。

依据：[ALIYUN::ESS::AlarmTask 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ess-alarmtask)（含 `GetResourceType` 属性摘要）。

## 何时采用、何时不适用

- 适用：指标数值在连续若干个统计周期内越过阈值即执行伸缩规则的场景。触发条件由 `MetricName` + `Statistics` + `Period` + `ComparisonOperator` + `Threshold` + `EvaluationCount` 共同构成。报警动作只能是伸缩规则（`AlarmAction` 填规则 ARI），只想收通知、不执行扩缩的场景不要用它；伸缩组与伸缩规则须先就绪，报警任务不创建规则。
- 不适用：`ComparisonOperator` 仅支持 `<=`、`<`、`>`、`>=`，`Threshold` 目前只开放数值类型。等值判断（如“状态等于某值”、`==`）、非数值条件（字符串、枚举状态）都不在报警任务能力范围内，须改用其他触发机制，不要试图用报警任务表达。
- 前提：指标已在云监控可查——要么是云监控系统指标，要么是已上报的自定义指标。

## 第一步：选 MetricType（system / custom）

- `system`：云监控为云产品预置的系统指标。需求的监控项已被对应云产品的系统 metric 覆盖、且其统计口径满足业务判断需要时选它；`MetricName` 必须取自该产品的 metric 定义，勿臆造。`system` 不需要 `GroupId`，也无需额外上报链路。
- `custom`：业务自行上报到云监控的自定义指标。监控项是业务自有口径（系统指标覆盖不了，如自报的队列积压数、业务层延迟）且已上报或能上报时选它；此时条件必填 `GroupId`（integer，自定义指标所属应用分组 ID），指标须已在该分组下可查。尚未上报或没有归属应用分组时，先补齐上报与分组，再配报警任务；上报频率要能支撑所选查询周期，上报间隔大于 `Period` 时周期内可能无数据或统计失真。
- 判断顺序：先查对应产品的系统 metric 清单是否覆盖需求 → 覆盖则 `system`；不覆盖再确认业务是否已/能上报自定义指标 → 是则 `custom` 并备好 `GroupId`；两者皆无，先解决指标采集，报警任务暂不适用。拿不准指标是否存在或口径时，先查云监控对应产品的指标定义与自定义监控上报配置；完整指标清单以官方文档为准，本页不维护指标白名单。

## 第二步：让 Statistics 与 Period 同指标定义一致

`Statistics` 与 `Period` 都必须与所定义 metric 一致，不是任意组合都有效。核对步骤：

1. 确定 `MetricType` 与 `MetricName`，在云监控对应产品的 metric 定义（`custom` 指标查自己的上报定义）中查到它支持的统计方法与聚合周期。
2. `Statistics` 只能取 `Average`、`Minimum`、`Maximum` 之一，且须是该指标定义支持的方法；指标按最大值定义却填 `Average` 属于口径错配。
3. `Period`（秒）官方资源文档列出的可用值为 `60`、`120`、`300`、`900`，默认 `300`；取值也须与指标定义一致。注意：`GetResourceType` 属性摘要的 AllowedValues 另含 `15`（摘录不完整），两处口径不一致；选型按产品文档的 60/120/300/900 判断，确需其他周期（如 15 秒粒度）先用 `GetResourceType` 核对当前 schema 并按指标定义确认，不要默认 `15` 可用。
4. 指标定义的周期或统计方法不在上述允许集内时，该指标不适合直接驱动报警任务：换用允许集内的指标，或（自定义指标）调整上报定义后再配置。
5. 将 `MetricType`、`MetricName`、`Statistics`、`Period` 四项一起回读核对，任何一项与指标定义不符都可能导致报警不触发或创建失败；先改组合再创建，不要指望服务端自动纠正。

任何字段在各来源口径不一致时的确认顺序：产品资源文档 → 现行 `GetResourceType` schema → 云监控该指标的 metric 定义（`custom` 查自己的上报定义）；以现行 schema 与指标定义共同确认，不把任一处摘录当成完整校验白名单。

## 第三步：按触发及时性定 Period 与 EvaluationCount

- `EvaluationCount`：连续探测几次都满足阈值条件才报警，默认 `3`，最小 `1`。
- 最短观测时长约等于 `Period × EvaluationCount`（连续 N 个周期都越限才触发）。这是下限估算，未计入指标上报与报警链路延迟，实际触发只会更晚。
- 常见组合的延迟量级（示意）：`Period=60`、`EvaluationCount=1` ≈ 60 秒（文档口径下最快的合法组合，单周期抖动即触发）；`Period=60`、缺省次数 3 ≈ 180 秒；`Period=300`（默认）、缺省次数 3 ≈ 900 秒；`Period=900`、`EvaluationCount=3` ≈ 2700 秒。
- 缺省组合的延迟陷阱：不写这两个属性时按默认 `Period=300`、`EvaluationCount=3` 生效，最短约 900 秒（15 分钟）。对触发及时性敏感的业务必须显式设置，不能依赖默认值。
- 操作判断：先按业务可接受的最大触发延迟倒推 `Period × EvaluationCount` 的上限，再在指标定义允许范围内权衡——探测次数多抗毛刺、防抖动，但延迟随次数线性增加；`EvaluationCount=1` 响应最快，也最容易被瞬时尖峰误触发。要求 1 分钟内响应的负载应选 60 秒周期并降低探测次数，同时确认该指标本身按 60 秒定义。若指标定义只支持长周期，或业务要求的及时性快于任何合法组合，报警任务满足不了，需另行评估其他触发机制。
- 排查“创建成功但报警不触发”：先确认云监控里该指标确有数据（`custom` 查上报链路与所属应用分组），再回读第二步的四项一致性与 `ComparisonOperator` 方向、`Threshold` 是否真被越过，并等满 `Period × EvaluationCount` 的最短观测时长再下结论；未到时长就断言“不触发”通常是误判。

## 合法与不合法组合示例

以“某指标定义为 60 秒周期、支持 Average 统计”为前提的示意组合（属性组合层面，非部署模板；数据源接线示例见[接线与字段核对专题](knowledge://clouds/aliyun/products/ess/resource-wiring.md)），完整取值以官方定义与 `GetResourceType` 为准：

合法（与指标定义一致）：
- `Period=60` + `Statistics=Average` + `EvaluationCount=1`：最短约 60 秒判定。
- `Period=60` + `Statistics=Average`，`EvaluationCount` 缺省（3）：最短约 180 秒判定，可过滤单次抖动。

不合法或不适用：
- `Period=30` 或 `180`：不在文档可用值 60/120/300/900 内。
- `Period=15`：见于 `GetResourceType` 摘要而文档可用值未列，使用前以现行 schema 与指标定义核对，不直接采用。
- `Statistics=Sum`、`SampleCount` 或分位数写法：不在 `Average`/`Minimum`/`Maximum` 枚举内。
- 该指标配 `Period=900` 或 `Statistics=Maximum`：取值虽在枚举内，但与指标定义（60 秒、Average）不一致，仍不可用。
- `ComparisonOperator` 写 `=`、`==` 或 `!=`：不支持，等值判断不适用。
- `Threshold` 传字符串（如 `"high"`）：只开放数值类型。
- `EvaluationCount=0`：最小为 1。
- `MetricType=custom` 但不填 `GroupId`：条件必填缺失。

另一前提的合法示例：指标定义为 300 秒周期、支持 Maximum 时，`MetricType=custom` + 已上报的自定义指标 + `GroupId` + `Statistics=Maximum` + `Period=300`，按周期内峰值判定，适合对峰值敏感、按上报节奏触发的场景。
