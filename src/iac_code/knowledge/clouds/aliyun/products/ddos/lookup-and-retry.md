# 资料核对与临时失败处理

## 何时采用

- 需要确认字段是否必填、取值是否完整、列表长度、嵌套结构、输出属性或更新行为时。
- 离线摘录与官方实时 schema 出现冲突，或官方页面只给出部分示例时。
- 查询官方资料时出现 DNS、超时、限流或服务临时不可用等错误，需要判断是否重试以及如何记录未知项时。

## 核对顺序

1. 先读本入口与对应专题，确认资源用途、适用条件与已知边界。
2. 涉及 ROS 字段、枚举、长度、输出或可更新性时，查官方资源定义；`ALIYUN::DDoSPro::Port` 使用 <https://help.aliyun.com/zh/ros/developer-reference/aliyun-ddospro-port>，`ALIYUN::DDoS::Policy` 使用 <https://help.aliyun.com/zh/ros/developer-reference/aliyun-ddos-policy>。
3. 涉及产品选型、实例生命周期或产品能力时，查 DDoS 防护产品文档；原生防护定位可从 <https://help.aliyun.com/zh/anti-ddos/anti-ddos-origin/what-is-anti-ddos-origin> 开始。
4. 只有前三类仍无法回答时，再查其他官方文档或 schema；不要把候选模板、历史示例或非官方摘录当作约束来源。

## 操作决策

- 判断“能不能这样配置”时，以 ROS 资源 schema 为主；判断“该不该这样设计”时，以产品文档为主。
- 需要完整字段定义时，优先使用官方资源页面或实时 `GetResourceType` 元数据；离线摘录只作为已提供事实，不用于推断缺失细节。
- 官方实时 schema 与离线摘录冲突时，以实时 schema 为准；如果实时来源仍不可用，将差异记录为未确认，不选择更宽松的解释。
- 文档只给出部分取值或示例时，称为常见示例，不当作完整枚举或校验白名单。
- 未核实字段保持未知；不要用默认值、空值或“文档没写就是不支持”来替代核实结论。
- DNS、超时、限流或文档服务临时错误不等于产品或资源不存在；可对同一官方来源做一次有界重试，仍失败时改用已核实的离线来源，并把无法核对的项目标记为未确认。
- 如果错误来自权限、参数不合法或 schema 校验失败，先修正输入或确认权限，不要把这类错误当作临时网络故障反复重试。

## 容易踩什么坑

- 不要凭字段名、产品名或 API/SDK 参数推断 ROS 层级、引用关系或产品能力。
- 不要把单个资源字段的存在反推为完整的实例生命周期或购买能力。
- 不要为了补齐未知而扩大搜索到非官方材料；这些材料只能提供线索，不能替代官方依据。
- 不要把临时网络故障当作资源不支持，也不要把本地校验成功当作云端部署或运行时验收。

## 官方依据

- DDoS 防护产品总览：<https://help.aliyun.com/zh/anti-ddos/>
- 什么是 DDoS 原生防护：<https://help.aliyun.com/zh/anti-ddos/anti-ddos-origin/what-is-anti-ddos-origin>
- `ALIYUN::DDoSPro::Port` 资源定义：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-ddospro-port>
- `ALIYUN::DDoS::Policy` 资源定义：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-ddos-policy>
