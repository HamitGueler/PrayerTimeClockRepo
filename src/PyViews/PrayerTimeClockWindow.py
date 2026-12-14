import math
from PyViews.QuranQuotePanel import QuranQuotePanel

from PySide6.QtCore import QElapsedTimer, QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QPixmap, QPolygonF, QRadialGradient
from PySide6.QtWidgets import (
    QProgressBar,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QSizePolicy,
    QSpacerItem,
    QVBoxLayout,
    QWidget,
)


class IslamicGirihOrnament(QWidget):
    """Curved Islamic mandala inspired by carved arabesque and illuminated girih."""

    IDLE_FRAME_MS = 80
    ADHAN_FRAME_MS = 33  # ~30 fps while the Adhan plays, so the light follows the voice

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(154, 154)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self._layer_cache = None
        self._critical_warning = False
        self._celebration = False
        self._audio_level = 0.0
        self._halo_level = 0.0
        self._speed_multiplier = 1.0
        self._reaction_strength = 1.0
        # Share of the widget used by the artwork; the rest is room for the
        # Adhan halo so it can fade out softly instead of being cut off.
        self._artwork_fraction = 1.0
        self._animation_clock = QElapsedTimer()
        self._animation_clock.start()
        self._animation_timer = QTimer(self)
        self._animation_timer.timeout.connect(self.update)
        self._animation_timer.start(self.IDLE_FRAME_MS)

    @staticmethod
    def _star(center, outer_radius, inner_radius, points=12, rotation=-math.pi / 2):
        vertices = []
        for index in range(points * 2):
            angle = rotation + index * math.pi / points
            radius = outer_radius if index % 2 == 0 else inner_radius
            vertices.append(QPointF(center.x() + math.cos(angle) * radius, center.y() + math.sin(angle) * radius))
        return QPolygonF(vertices)

    @staticmethod
    def _regular_polygon(center, radius, points, rotation=-math.pi / 2):
        return QPolygonF([
            QPointF(center.x() + math.cos(rotation + index * math.tau / points) * radius,
                    center.y() + math.sin(rotation + index * math.tau / points) * radius)
            for index in range(points)
        ])

    def _render(self, layer):
        ratio = self.devicePixelRatioF()
        pixmap = QPixmap(int(self.width() * ratio), int(self.height() * ratio))
        pixmap.setDevicePixelRatio(ratio)
        pixmap.fill(Qt.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)
        center = QPointF(self.width() / 2, self.height() / 2)
        # The approved SVG is drawn in a 138 x 138 ornament coordinate system
        # (outer circle r=69) and displayed at 154 px.  Keep those coordinates
        # instead of approximating the shapes from the widget radius.
        scale = self._artwork_scale()
        radius = 69.0 * scale
        if self._critical_warning:
            gold, pale_gold = QColor(255, 121, 134, 218), QColor(255, 161, 169, 224)
            teal_fill, deep_fill = QColor(167, 22, 42, 112), QColor(82, 8, 20, 232)
            inner_fill, belt_fill = QColor(132, 14, 33, 172), QColor(184, 28, 47, 218)
            center_fill = QColor(255, 83, 102, 224)
        elif self._celebration:
            gold, pale_gold = QColor(255, 213, 106, 245), QColor(255, 255, 244, 242)
            teal_fill, deep_fill = QColor(255, 224, 150, 94), QColor(35, 32, 22, 224)
            inner_fill, belt_fill = QColor(255, 244, 205, 154), QColor(224, 175, 70, 224)
            center_fill = QColor(255, 250, 221, 248)
        else:
            # Keep the approved teal/gold character, but use enough luminance
            # and opacity to remain legible on the physical display in daylight.
            gold, pale_gold = QColor(255, 207, 92, 242), QColor(255, 231, 154, 244)
            teal_fill, deep_fill = QColor(24, 166, 151, 112), QColor(4, 43, 48, 232)
            inner_fill, belt_fill = QColor(17, 126, 119, 194), QColor(37, 190, 173, 226)
            center_fill = QColor(244, 180, 55, 244)

        if layer == "base":
            painter.setPen(QPen(gold, 1.0 * scale))
            painter.setBrush(deep_fill)
            painter.drawEllipse(center, radius, radius)

        def preview_path(points):
            """Build one of the exact paths used by the approved SVG preview."""
            path = QPainterPath(center + QPointF(points[0][0], points[0][1]) * scale)
            for command in points[1:]:
                path.cubicTo(*[
                    center + QPointF(command[index], command[index + 1]) * scale
                    for index in range(0, 6, 2)
                ])
            return path

        outer_petal = (
            (0, -44),
            (10, -45, 13, -53, 0, -63),
            (-13, -53, -10, -45, 0, -44),
        )
        lancet = (
            (0, -27),
            (10, -31, 14, -41, 0, -52),
            (-14, -41, -10, -31, 0, -27),
        )

        def draw_rotated_path(path, angle, pen, brush):
            painter.save()
            painter.translate(center)
            painter.rotate(angle)
            painter.translate(-center)
            painter.setPen(pen)
            painter.setBrush(brush)
            painter.drawPath(path)
            painter.restore()

        if layer == "outer":
            path = preview_path(outer_petal)
            for index in range(24):
                draw_rotated_path(
                    path,
                    index * 15,
                    QPen(gold, 1.0 * scale),
                    teal_fill,
                )

            # Exact dotted r=57 ring from the preview plus the visible outer
            # closure ring the Pi rendering previously lost.
            painter.setPen(QPen(pale_gold, 2.0 * scale, Qt.DotLine))
            painter.setBrush(Qt.NoBrush)
            painter.drawEllipse(center, 57.0 * scale, 57.0 * scale)
            painter.setPen(QPen(gold, 1.0 * scale))
            painter.drawEllipse(center, radius, radius)

        if layer == "middle":
            path = preview_path(lancet)
            for index in range(12):
                draw_rotated_path(
                    path,
                    index * 30,
                    QPen(pale_gold, 1.0 * scale),
                    teal_fill,
                )

            belt_points = (
                (0, -39), (10, -31), (20, -33), (23, -23), (34, -19), (31, -9),
                (39, 0), (31, 9), (34, 19), (23, 23), (20, 33), (10, 31),
                (0, 39), (-10, 31), (-20, 33), (-23, 23), (-34, 19), (-31, 9),
                (-39, 0), (-31, -9), (-34, -19), (-23, -23), (-20, -33),
                (-10, -31),
            )
            belt = QPainterPath(center + QPointF(*belt_points[0]) * scale)
            for point in belt_points[1:]:
                belt.lineTo(center + QPointF(*point) * scale)
            belt.closeSubpath()
            for width, color in ((9.0, deep_fill), (6.0, belt_fill), (1.35, pale_gold)):
                painter.setPen(QPen(color, width * scale, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                painter.setBrush(Qt.NoBrush)
                painter.drawPath(belt)

        if layer == "inner":
            path = preview_path(lancet)
            for index in range(24):
                painter.save()
                painter.translate(center)
                painter.rotate(index * 15)
                painter.scale(0.51, 0.51)
                painter.translate(-center)
                painter.setPen(QPen(gold, 0.85 * scale))
                painter.setBrush(inner_fill)
                painter.drawPath(path)
                painter.restore()
            painter.setBrush(Qt.NoBrush)
            painter.setPen(QPen(pale_gold, 1.0 * scale))
            painter.drawEllipse(center, 19.5 * scale, 19.5 * scale)
            painter.drawEllipse(center, 11.5 * scale, 11.5 * scale)
            painter.setBrush(center_fill)
            painter.drawPolygon(self._star(center, 8.1 * scale, 5.7 * scale, points=8))
            painter.setBrush(deep_fill)
            painter.drawEllipse(center, 2.4 * scale, 2.4 * scale)
        painter.end()
        return pixmap

    def paintEvent(self, event):
        if self._layer_cache is None:
            self._layer_cache = {
                layer: self._render(layer)
                for layer in ("base", "outer", "middle", "inner")
            }
        painter = QPainter(self)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)
        level = min(1.8, self._audio_level * self._reaction_strength)
        seconds = self._animation_clock.elapsed() / 1000.0
        rotations = (
            # Keep the approved resting geometry at its original size. The
            # middle and inner artwork already has enough transparent margin
            # inside the layer pixmap to pulse without being clipped.
            # Match prayerclock-adhan-state-preview.svg exactly: the outer
            # artwork only rotates; the middle and inner layers carry the
            # visible scale pulse.
            ("outer", seconds * self._speed_multiplier * 360.0 / 126.0, 0.0),
            ("middle", -seconds * self._speed_multiplier * 360.0 / 148.0, 0.14),
            ("inner", seconds * self._speed_multiplier * 360.0 / 109.0, 0.24),
        )
        center = QPointF(self.width() / 2, self.height() / 2)
        if self._halo_level > 0.003:
            self._paint_halo(painter, center)
        painter.drawPixmap(0, 0, self._layer_cache["base"])
        for layer, angle, response in rotations:
            painter.save()
            painter.translate(center)
            reactive_scale = 1.0 + level * response
            painter.scale(reactive_scale, reactive_scale)
            painter.rotate(angle)
            painter.translate(-center)
            painter.setOpacity(min(1.0, 0.91 + level * 0.09))
            painter.drawPixmap(0, 0, self._layer_cache[layer])
            painter.restore()

    def _artwork_scale(self):
        return min(self.width(), self.height()) * self._artwork_fraction / 154.0

    def _paint_halo(self, painter, center):
        """Soft, strong light around the ornament that fades out to the edge.

        The halo is clipped to the area outside the artwork, so the rings stay
        legible. Its brightness follows the voice; its reach breathes with it.
        """
        ornament_radius = 69.0 * self._artwork_scale()
        max_radius = min(self.width(), self.height()) / 2.0
        intensity = min(1.0, self._halo_level * self._reaction_strength)
        reach = ornament_radius + max(4.0, (max_radius - ornament_radius) * (0.7 + 0.3 * intensity))
        outside = QPainterPath()
        outside.addRect(QRectF(self.rect()))
        outside.addEllipse(center, ornament_radius - 0.5, ornament_radius - 0.5)
        outside.setFillRule(Qt.OddEvenFill)
        gradient = QRadialGradient(center, reach)
        edge = ornament_radius / reach
        warm = QColor(255, 120, 130) if self._critical_warning else QColor(255, 226, 150)
        for stop, alpha in ((edge, 235), (edge + (1 - edge) * 0.18, 170),
                            (edge + (1 - edge) * 0.45, 80), (1.0, 0)):
            color = QColor(warm)
            color.setAlpha(round(alpha * intensity))
            gradient.setColorAt(min(1.0, stop), color)
        painter.save()
        painter.setClipPath(outside)
        painter.setPen(Qt.NoPen)
        painter.setBrush(gradient)
        painter.drawEllipse(center, reach, reach)
        painter.restore()

    def set_artwork_fraction(self, fraction):
        fraction = max(0.5, min(1.0, float(fraction)))
        if abs(fraction - self._artwork_fraction) < 0.001:
            return
        self._artwork_fraction = fraction
        self._layer_cache = None
        self.update()

    def set_audio_level(self, level):
        level = max(0.0, min(1.0, float(level)))
        if abs(self._audio_level - level) < 0.002 and (level > 0.0 or self._halo_level <= 0.003):
            return
        self._audio_level = level
        # The halo jumps up with the voice and fades out slowly afterwards.
        if level >= self._halo_level:
            self._halo_level = level
        else:
            self._halo_level += (level - self._halo_level) * 0.12
            if self._halo_level < 0.003:
                self._halo_level = 0.0
        active = level > 0.0 or self._halo_level > 0.0
        frame = self.ADHAN_FRAME_MS if active else self.IDLE_FRAME_MS
        if self._animation_timer.interval() != frame:
            self._animation_timer.setInterval(frame)
        self.update()

    def set_animation_speed(self, multiplier):
        self._speed_multiplier = max(0.1, min(2.5, float(multiplier)))
        self.update()

    def set_reaction_strength(self, multiplier):
        self._reaction_strength = max(0.0, min(2.5, float(multiplier)))
        self.update()

    def set_critical_warning(self, critical):
        critical = bool(critical)
        if self._critical_warning == critical:
            return
        self._critical_warning = critical
        self._layer_cache = None
        self.update()

    def set_celebration(self, celebration):
        celebration = bool(celebration)
        if self._celebration == celebration:
            return
        self._celebration = celebration
        self._layer_cache = None
        self.update()

    def resizeEvent(self, event):
        self._layer_cache = None
        super().resizeEvent(event)


class IslamicPatternBackground(QWidget):
    """Continuous, restrained stepped-star pattern used across the whole screen."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._cache = None

    def _render_tile(self):
        ratio = self.devicePixelRatioF()
        width, height = 192, 128
        pixmap = QPixmap(int(width * ratio), int(height * ratio))
        pixmap.setDevicePixelRatio(ratio)
        pixmap.fill(Qt.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setBrush(Qt.NoBrush)
        line = QColor(79, 121, 111, 68)
        painter.setPen(QPen(line, 1.5, Qt.SolidLine, Qt.SquareCap, Qt.MiterJoin))

        star = QPolygonF([
            QPointF(72, 16), QPointF(84, 28), QPointF(108, 28), QPointF(120, 16),
            QPointF(120, 40), QPointF(136, 56), QPointF(136, 72), QPointF(120, 88),
            QPointF(120, 112), QPointF(108, 100), QPointF(84, 100), QPointF(72, 112),
            QPointF(72, 88), QPointF(56, 72), QPointF(56, 56), QPointF(72, 40),
        ])
        painter.drawPolygon(star)
        painter.drawEllipse(QPointF(96, 64), 27, 27)

        paths = (
            ((0, 0), (48, 0), (64, 16), (72, 16)),
            ((120, 16), (128, 16), (144, 0), (192, 0)),
            ((0, 128), (48, 128), (64, 112), (72, 112)),
            ((120, 112), (128, 112), (144, 128), (192, 128)),
            ((0, 24), (40, 64), (56, 64)),
            ((0, 40), (32, 72), (56, 96), (56, 112)),
            ((192, 24), (152, 64), (136, 64)),
            ((192, 40), (160, 72), (136, 96), (136, 112)),
            ((0, 104), (40, 64), (56, 64)),
            ((192, 104), (152, 64), (136, 64)),
        )
        for points in paths:
            painter.drawPolyline(QPolygonF([QPointF(x, y) for x, y in points]))
        painter.end()
        return pixmap

    def paintEvent(self, event):
        if self._cache is None:
            self._cache = self._render_tile()
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#071217"))
        painter.drawTiledPixmap(self.rect(), self._cache)

    def changeEvent(self, event):
        self._cache = None
        super().changeEvent(event)


class OrientalClockPanel(QFrame):
    """Paints a calm mihrab silhouette over the shared background lattice."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._celebration = False
        self._audio_level = 0.0
        self._speed_multiplier = 1.0
        self._reaction_strength = 1.0
        self._density_multiplier = 1.0
        self._particle_size_multiplier = 1.0
        self._particle_clock = QElapsedTimer()
        self._particle_clock.start()
        self._particle_timer = QTimer(self)
        self._particle_timer.timeout.connect(self.update)
        self._particle_timer.start(80)

    def set_celebration(self, celebration):
        self._celebration = bool(celebration)
        self.update()

    def set_audio_level(self, level):
        level = max(0.0, min(1.0, float(level)))
        if abs(self._audio_level - level) < 0.002:
            return
        self._audio_level = level
        self.update()

    def set_animation_speed(self, multiplier):
        self._speed_multiplier = max(0.1, min(2.5, float(multiplier)))
        self.update()

    def set_reaction_strength(self, multiplier):
        self._reaction_strength = max(0.0, min(2.5, float(multiplier)))
        self.update()

    def set_particle_density(self, multiplier):
        self._density_multiplier = max(0.4, min(2.0, float(multiplier)))
        self.update()

    def set_particle_size(self, multiplier):
        self._particle_size_multiplier = max(0.75, min(2.25, float(multiplier)))
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        seconds = self._particle_clock.elapsed() / 1000.0
        level = min(1.8, (self._audio_level ** 0.72) * self._reaction_strength)
        base_count = round((31 if self._celebration else 25) * self._density_multiplier)
        # Always iterate over the full Adhan particle set. Audio only fades the
        # extra particles in; it must never add/remove objects between frames,
        # which looked like stuttering on the Raspberry Pi.
        extra_count = 14 if self._celebration else 12
        count = base_count + extra_count
        palette = (
            (QColor(255, 255, 245), QColor(255, 210, 102))
            if self._celebration
            else (QColor(86, 226, 205), QColor(226, 189, 104))
        )
        top, bottom = 34.0, max(35.0, self.height() - 26.0)
        height = bottom - top
        for index in range(count):
            phase = (index * 0.61803398875) % 1.0
            speed = 0.012 + (index % 5) * 0.0025
            progress = (phase + seconds * speed * self._speed_multiplier) % 1.0
            x = 24.0 + ((index * 83) % max(1, self.width() - 48))
            x += math.sin(seconds * 0.22 + index * 1.7) * (3.0 + index % 4)
            y = bottom - progress * height
            breath = 0.5 + 0.5 * math.sin(seconds * 1.05 + index * 0.91)
            pulse_scale = 0.78 + 0.52 * breath
            radius = (1.45 + (index % 4) * 0.52) * (1.28 if self._celebration else 1.0)
            radius *= self._particle_size_multiplier
            radius *= pulse_scale
            color = QColor(palette[index % len(palette)])
            base_alpha = 214 if self._celebration else 184
            if index >= base_count:
                base_alpha *= level
            glow = 0.62 + 0.38 * breath + level * 0.52
            color.setAlpha(min(255, round(base_alpha * glow)))
            painter.setPen(Qt.NoPen)
            outer_halo = QColor(color)
            outer_halo.setAlpha(max(18, round(color.alpha() * (0.18 + 0.09 * breath + 0.08 * level))))
            painter.setBrush(outer_halo)
            painter.drawEllipse(QPointF(x, y), radius * (3.94 + 0.77 * level), radius * (3.94 + 0.77 * level))
            inner_halo = QColor(color)
            inner_halo.setAlpha(max(30, round(color.alpha() * (0.34 + 0.12 * breath + 0.1 * level))))
            painter.setBrush(inner_halo)
            painter.drawEllipse(QPointF(x, y), radius * (2.35 + 0.45 * level), radius * (2.35 + 0.45 * level))
            painter.setBrush(color)
            painter.drawEllipse(QPointF(x, y), radius, radius)

        painter.setBrush(Qt.NoBrush)
        painter.setPen(QPen(QColor(202, 166, 91, 34), 1.2))
        painter.drawLine(26, 32, self.width() - 26, 32)

        # Nested pointed mihrab arches frame the time.
        arch = QPainterPath()
        left, right, top, bottom = 34.0, self.width() - 34.0, 51.0, 286.0
        arch.moveTo(left, bottom)
        arch.lineTo(left, 138)
        arch.cubicTo(left, 92, self.width() * 0.34, 77, self.width() / 2, top)
        arch.cubicTo(self.width() * 0.66, 77, right, 92, right, 138)
        arch.lineTo(right, bottom)
        painter.setPen(QPen(QColor(86, 215, 193, 26), 1.3))
        painter.drawPath(arch)
        inner_arch = QPainterPath()
        inner_arch.moveTo(left + 8, bottom)
        inner_arch.lineTo(left + 8, 143)
        inner_arch.cubicTo(left + 8, 102, self.width() * 0.36, 87, self.width() / 2, top + 12)
        inner_arch.cubicTo(self.width() * 0.64, 87, right - 8, 102, right - 8, 143)
        inner_arch.lineTo(right - 8, bottom)
        painter.setPen(QPen(QColor(202, 166, 91, 22), 1.0))
        painter.drawPath(inner_arch)

        # Small ornamental corner fans.
        painter.setPen(QPen(QColor(86, 215, 193, 34), 1.0))
        for mirrored in (False, True):
            origin_x = 34 if not mirrored else self.width() - 34
            direction = 1 if not mirrored else -1
            for radius in (10, 17, 24):
                painter.drawArc(QRectF(origin_x - radius if not mirrored else origin_x,
                                       337, radius, radius), 0 if not mirrored else 90 * 16, 90 * 16)
            painter.drawLine(origin_x, 361, origin_x + direction * 31, 361)


class IslamicBorderFrame(QFrame):
    """Fine illuminated frame with small eightfold arabesques in the corners."""

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setBrush(Qt.NoBrush)
        inset = 4.5
        painter.setPen(QPen(QColor(211, 170, 93, 76), 1.0))
        painter.drawRoundedRect(
            QRectF(inset, inset, self.width() - 2 * inset, self.height() - 2 * inset),
            10,
            10,
        )
        painter.setPen(QPen(QColor(86, 215, 193, 64), 0.9))
        for x, y, sx, sy in (
            (inset + 9, inset + 9, 1, 1),
            (self.width() - inset - 9, inset + 9, -1, 1),
            (inset + 9, self.height() - inset - 9, 1, -1),
            (self.width() - inset - 9, self.height() - inset - 9, -1, -1),
        ):
            path = QPainterPath(QPointF(x, y + sy * 8))
            path.quadTo(QPointF(x + sx * 2, y + sy * 2), QPointF(x + sx * 8, y))
            path.quadTo(QPointF(x + sx * 2, y - sy * 2), QPointF(x, y - sy * 8))
            painter.drawPath(path)


class SpecialEventTags(QWidget):
    """A shared day heading followed by every matching event tag."""

    def __init__(self, heading="", parent=None):
        super().__init__(parent)
        row = QHBoxLayout(self)
        row.setContentsMargins(7, 3, 7, 3)
        row.setSpacing(6)
        self.heading = QLabel(heading)
        self.heading.setObjectName("eventHeading")
        self.heading.setVisible(bool(heading))
        row.addWidget(self.heading, 0, Qt.AlignVCenter)
        self.row = row
        self.tags = []
        row.addStretch(1)
        self.hide()

    def setTags(self, values):
        values = list(values)
        while len(self.tags) < len(values):
            tag = QLabel()
            tag.setObjectName("eventTag")
            tag.setAlignment(Qt.AlignCenter)
            self.tags.append(tag)
            self.row.insertWidget(self.row.count() - 1, tag, 0, Qt.AlignVCenter)
        for index, tag in enumerate(self.tags):
            if index < len(values):
                tag.setText(values[index])
                tag.show()
            else:
                tag.clear()
                tag.hide()
        self.setVisible(bool(values))


class Ui_MainWindow:
    PRAYERS = (
        ("fajr", "FAJR"),
        ("shroq", "SHURŪQ"),
        ("zohr", "DHUHR"),
        ("asr", "ASR"),
        ("magrb", "MAGHRIB"),
        ("isha", "ISHA"),
    )

    def setupUi(self, main_window: QMainWindow):
        main_window.setObjectName("MainWindow")
        main_window.resize(1024, 600)
        main_window.setMinimumSize(800, 480)

        self.centralwidget = IslamicPatternBackground(main_window)
        self.centralwidget.setObjectName("centralwidget")
        root = QVBoxLayout(self.centralwidget)
        root.setContentsMargins(24, 18, 24, 16)
        root.setSpacing(12)

        content = QHBoxLayout()
        content.setSpacing(18)
        content.addWidget(self._build_clock_panel(), 3)
        content.addWidget(self._build_today_panel(), 2)
        root.addLayout(content, 1)
        root.addWidget(self._build_tomorrow_panel())

        main_window.setCentralWidget(self.centralwidget)
        self.retranslateUi(main_window)

    def _build_clock_panel(self):
        self.clockPanel = OrientalClockPanel()
        self.clockPanel.setObjectName("clockPanel")
        layout = QVBoxLayout(self.clockPanel)
        layout.setContentsMargins(24, 15, 24, 16)
        layout.setSpacing(0)

        status_row = QHBoxLayout()
        self.current_location = QLabel()
        self.current_location.setObjectName("current_location")
        status_row.addWidget(self.current_location)
        status_row.addStretch()

        self.update_status_panel = QWidget()
        self.update_status_panel.setObjectName("update_status_panel")
        # One compact line: status, time of the last update, WLAN.
        update_status_top = QHBoxLayout(self.update_status_panel)
        update_status_top.setContentsMargins(12, 2, 4, 2)
        update_status_top.setSpacing(10)

        self.led_sign = QLabel("●")
        self.led_sign.setObjectName("led_sign")
        self.led_sign.setToolTip("Datenverbindung")
        self.led_sign.setFixedSize(18, 24)
        self.led_sign.setAlignment(Qt.AlignCenter)
        update_status_top.addWidget(self.led_sign)

        self.last_updated_descrition = QLabel()
        self.last_updated_descrition.setObjectName("last_updated_descrition")
        self.last_updated_descrition.setAlignment(Qt.AlignVCenter)
        update_status_top.addWidget(self.last_updated_descrition)
        self.last_updated_time = QLabel()
        self.last_updated_time.setObjectName("last_updated_time")
        self.last_updated_time.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        update_status_top.addWidget(self.last_updated_time)

        self.wifi_status_button = QPushButton()
        self.wifi_status_button.setObjectName("wifi_status_button")
        self.wifi_status_button.setFixedSize(28, 28)
        self.wifi_status_button.setToolTip("WLAN-Status")
        update_status_top.addWidget(self.wifi_status_button)

        self.fallback_horizon = QLabel()
        self.fallback_horizon.setObjectName("fallback_horizon")
        self.fallback_horizon.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.fallback_horizon.hide()
        policy = self.fallback_horizon.sizePolicy()
        policy.setRetainSizeWhenHidden(True)
        self.fallback_horizon.setSizePolicy(policy)
        status_row.addWidget(self.update_status_panel)

        self.refresh_button = QPushButton()
        self.refresh_button.setObjectName("refresh_button")
        self.refresh_button.setFixedSize(34, 34)
        status_row.addWidget(self.refresh_button)
        self.settings_button = QPushButton()
        self.settings_button.setObjectName("settings_button")
        self.settings_button.setFixedSize(34, 34)
        self.settings_button.setToolTip("Einstellungen öffnen")
        status_row.addWidget(self.settings_button)
        status_row.setSpacing(7)
        layout.addLayout(status_row)

        self.time_panel = QWidget()
        self.time_panel.setObjectName("time_panel")
        time_row = QHBoxLayout(self.time_panel)
        time_row.setContentsMargins(0, 0, 0, 0)
        self.time_row = time_row
        time_row.setSpacing(8)
        self.current_time = QLabel()
        self.current_time.setObjectName("current_time")
        self.current_time.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        time_row.addWidget(self.current_time, 1)

        ornament_column = QVBoxLayout()
        self.ornament_column = ornament_column
        ornament_column.setContentsMargins(0, 18, 0, 0)
        ornament_column.addStretch(1)
        self.islamic_ornament = IslamicGirihOrnament()
        ornament_column.addWidget(self.islamic_ornament, 0, Qt.AlignHCenter | Qt.AlignBottom)
        time_row.addLayout(ornament_column)
        layout.addWidget(self.time_panel, 1)

        self.current_date = QLabel()
        self.current_date.setObjectName("current_date")
        layout.addWidget(self.current_date)

        self.hijri_date = QLabel()
        self.hijri_date.setObjectName("hijri_date")
        layout.addWidget(self.hijri_date)

        self.islamic_event = SpecialEventTags("HEUTE")
        self.islamic_event.setObjectName("islamic_event")
        layout.addWidget(self.islamic_event)

        divider = QFrame()
        divider.setObjectName("divider")
        divider.setFrameShape(QFrame.HLine)
        layout.addWidget(divider)

        next_row = QHBoxLayout()
        next_col = QVBoxLayout()
        self.rest_time_description = QLabel()
        self.rest_time_description.setObjectName("rest_time_description")
        next_col.addWidget(self.rest_time_description)
        self.rest_time = QLabel()
        self.rest_time.setObjectName("rest_time")
        next_col.addWidget(self.rest_time)
        self.next_prayer_progress = QProgressBar()
        self.next_prayer_progress.setObjectName("next_prayer_progress")
        self.next_prayer_progress.setRange(0, 1000)
        self.next_prayer_progress.setTextVisible(False)
        next_col.addWidget(self.next_prayer_progress)
        # Match the approved 1024 px preview: the countdown owns roughly
        # three fifths of the row and the midnight block begins clearly in
        # the right-hand part of the clock panel.
        next_row.addLayout(next_col, 5)

        midnight_col = QVBoxLayout()
        midnight_col.setContentsMargins(8, 0, 0, 0)
        self.midnight_label = QLabel()
        self.midnight_label.setObjectName("midnight_label")
        self.midnight_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        midnight_col.addWidget(self.midnight_label)
        self.midnight_time = QLabel()
        self.midnight_time.setObjectName("midnight_time")
        self.midnight_time.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        midnight_col.addWidget(self.midnight_time)
        next_row.addLayout(midnight_col, 3)
        layout.addLayout(next_row)

        self.retry_time = QLabel()
        self.retry_time.setObjectName("retry_time")
        self.retry_time.setWordWrap(True)
        self.retry_time.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        policy = QSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
        policy.setRetainSizeWhenHidden(True)
        self.retry_time.setSizePolicy(policy)
        # Error text and remaining fallback share one line below the
        # countdown, so the status pill at the top stays a single line.
        warning_row = QHBoxLayout()
        warning_row.setSpacing(12)
        warning_row.addWidget(self.retry_time, 1)
        warning_row.addWidget(self.fallback_horizon)
        layout.addLayout(warning_row)

        self.quran_panel = QuranQuotePanel()
        self.quran_arabic = self.quran_panel.arabic
        self.quran_translation = self.quran_panel.translation
        layout.addWidget(self.quran_panel)
        return self.clockPanel

    def _build_today_panel(self):
        panel = IslamicBorderFrame()
        panel.setObjectName("todayPanel")
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(5)

        title = QLabel("HEUTIGE GEBETSZEITEN")
        title.setObjectName("sectionTitle")
        layout.addWidget(title)

        self.prayer_badges = []
        for key, title_text in self.PRAYERS:
            box = QGroupBox()
            box.setObjectName(f"{key}_box")
            row = QHBoxLayout(box)
            row.setContentsMargins(15, 5, 15, 5)

            name = QLabel(title_text)
            name.setObjectName(f"current_day_{key}")
            badge = QLabel("")
            badge.setObjectName("prayerBadge")
            name_column = QVBoxLayout()
            name_column.setSpacing(0)
            name_column.addWidget(name)
            name_column.addWidget(badge)
            time = QLabel("00:00")
            time.setObjectName(f"current_day_{key}_time")
            time.setProperty("prayerTime", True)
            time.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            row.addLayout(name_column)
            row.addStretch()
            row.addWidget(time)
            self.prayer_badges.append(badge)
            setattr(self, f"current_day_{key}", name)
            setattr(self, f"current_day_{key}_time", time)
            setattr(self, f"{key}_box", box)
            layout.addWidget(box, 1)
        return panel

    def _build_tomorrow_panel(self):
        self.next_day_prayers_box = IslamicBorderFrame()
        self.next_day_prayers_box.setObjectName("next_day_prayers_box")
        layout = QVBoxLayout(self.next_day_prayers_box)
        layout.setContentsMargins(18, 8, 18, 10)
        layout.setSpacing(5)

        heading = QHBoxLayout()
        heading.setSpacing(18)
        self.next_day_description = QLabel()
        self.next_day_description.setObjectName("next_day_description")
        self.next_day_description.setMinimumWidth(100)
        self.next_day_description.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Preferred)
        heading.addWidget(self.next_day_description, 0, Qt.AlignLeft | Qt.AlignVCenter)
        self.next_day_date = QLabel()
        self.next_day_date.setObjectName("next_day_date")
        self.next_day_date.setMinimumWidth(120)
        self.next_day_date.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Preferred)
        self.next_day_date.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.next_day_date.hide()
        self.tomorrow_islamic_notice = SpecialEventTags()
        self.tomorrow_islamic_notice.setObjectName("tomorrow_islamic_notice")
        self.tomorrow_islamic_notice.hide()
        heading.addWidget(self.tomorrow_islamic_notice, 1)
        heading.addStretch()
        layout.addLayout(heading)

        prayers = QGridLayout()
        prayers.setHorizontalSpacing(8)
        for column, (key, title_text) in enumerate(self.PRAYERS):
            box = QGroupBox()
            box.setObjectName(f"next_day_{key}_box")
            inner = QVBoxLayout(box)
            inner.setContentsMargins(7, 4, 7, 5)
            inner.setSpacing(0)
            name = QLabel(title_text)
            name.setAlignment(Qt.AlignCenter)
            name.setObjectName(f"next_day_{key}")
            time = QLabel("00:00")
            time.setAlignment(Qt.AlignCenter)
            time.setObjectName(f"next_day_{key}_time")
            inner.addWidget(name)
            inner.addWidget(time)
            setattr(self, f"next_day_{key}_box", box)
            setattr(self, f"next_day_{key}", name)
            setattr(self, f"next_day_{key}_time", time)
            prayers.addWidget(box, 0, column)
        layout.addLayout(prayers)
        return self.next_day_prayers_box

    def retranslateUi(self, main_window: QMainWindow):
        main_window.setWindowTitle("PrayerTimeClock")
        self.current_location.setText("BERLIN")
        self.current_time.setText("23:35")
        self.current_date.setText("Dienstag, 04. Februar 2025")
        self.hijri_date.setText("5. Schaʿbān 1446")
        self.islamic_event.setTags([])
        self.last_updated_descrition.setText("AKTUELL")
        self.last_updated_time.setText("04.02.2025 · 23:35")
        self.refresh_button.setText("↻")
        self.settings_button.setText("⚙")
        self.wifi_status_button.setText("")
        self.rest_time_description.setText("NÄCHSTES GEBET · FAJR")
        self.rest_time.setText("06:08:18")
        self.midnight_label.setText("ISLAMISCHE MITTERNACHT")
        self.midnight_time.setText("00:47")
        self.retry_time.setText("Neuer Verbindungsversuch in 05:00")
        self.quran_arabic.setText("إِنَّ مَعَ الْعُسْرِ يُسْرًا")
        self.quran_translation.setText("„Gewiss, mit der Erschwernis ist Erleichterung.“ · Qurʾān 94:6")
        self.next_day_description.setText("MORGEN")
        self.next_day_date.setText("05.02.2025")
