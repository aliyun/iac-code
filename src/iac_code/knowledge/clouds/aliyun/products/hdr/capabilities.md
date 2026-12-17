# HDR 能力与容灾技术选型

返回 [混合云容灾 HDR 产品入口](knowledge://clouds/aliyun/products/hdr/hdr.md)。

## 何时采用

- 本地数据中心故障、长时间维护或重大灾害时，需要在阿里云上恢复业务并缩短停机时间。
- 数据需要本地与云上双重保护；灾难后可在云端恢复数据库、虚拟机或物理机整机。
- 规划时需要明确 RPO（可容忍的数据丢失窗口）与 RTO（恢复运行时间目标），并安排故障转移、故障恢复与演练。
- 可配合灾备一体机强化数据安全与业务连续性；硬件方案以官方产品文档为准。

## 选择复制技术

官方概览建议：一般情况下选择云盘异步复制型容灾；在 ECS 数量小、应用规模小、总数据量小且操作系统兼容时，可选择连续复制型容灾（CDR）（[产品概览](https://help.aliyun.com/zh/hdr/product-overview/what-is-hybrid-disaster-recovery)）。

### 云盘异步复制型容灾

适合 ECS 数量较多、操作系统多样、数据量较大，或要求客户端无侵入、使用 ESSD 云盘、更高单盘复制吞吐的场景：

- 基于 ESSD 云盘异步复制，RPO 可低至 15 分钟，RTO 为分钟级。
- 无客户端侵入，不占用 ECS 资源。
- 单盘复制吞吐上限为 100 MB/s，单站点对复制吞吐无上限。
- 兼容绝大多数操作系统，但云盘类型仅支持 ESSD。
- 暂不支持沙箱演练。

### 连续复制型容灾（CDR）

适合不超过 10 台 ECS、应用规模小、数据量小且操作系统兼容 CDR，或明确需要沙箱演练的场景：

- RPO/RTO 为 1-5 分钟，实际取决于 ECS 写入量。
- 需要安装客户端，会占用 ECS 资源；Windows 客户端安装后需重启。
- 单盘复制吞吐上限为 30 MB/s，单站点对复制吞吐上限为 50 MB/s。
- 支持沙箱演练。
- 仅支持指定的 Windows 与 Linux 系统，兼容所有云盘类型。

## 决策边界

- 需要沙箱演练时优先考虑 CDR；要求无客户端侵入、ESSD 云盘或更高单盘复制吞吐时优先考虑云盘异步复制型容灾。
- 前提冲突时回到官方兼容性说明选择，不强行套用单一技术。
- 复制技术选择影响的是容灾方案，不直接映射为 `ALIYUN::HDR::SitePair` 的属性。若模板只负责创建站点配对，资源配置判断见 [创建与核对 HDR 站点配对](knowledge://clouds/aliyun/products/hdr/create-site-pair.md)；它也不是配对类型 `SitePairType` 的取值来源，跨可用区与否的拓扑决策见 [选择 HDR 站点配对拓扑与配对类型](knowledge://clouds/aliyun/products/hdr/choose-site-pair-topology.md)。

## 来源

- [产品概览与复制技术选型](https://help.aliyun.com/zh/hdr/product-overview/what-is-hybrid-disaster-recovery)
- [混合云容灾服务](https://help.aliyun.com/zh/hdr/)
